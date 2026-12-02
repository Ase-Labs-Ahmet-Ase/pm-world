"""S-02: Haftkosten je persönlicher Abrechnung und Deckung der Gesamtanstalt.

Die Personenbeträge beziehen sich auf eine Abrechnungsperiode. Die Anstaltsrechnung
summiert alle in ihrer Berichtsperiode fälligen Abrechnungen. Gleiche Fälle dürfen
als Gruppen eingegeben werden. Als persönlicher Lohn gilt der verfügbare Lohn
nach der normalen Einkommensabrechnung. Der Bürgertopfbeitrag ist bereits gebucht.
"""
from decimal import Decimal
import argparse
import json
from pathlib import Path


def custody_account(personal, entitlement, cost, protected):
    """Eine Abrechnung. Der geschützte Teil des verfügbaren Lohns ist als Eingabe anzugeben."""
    if not all(Decimal(str(x)).is_finite() and x >= 0 for x in (personal, entitlement, cost, protected)):
        raise ValueError('Kontobeträge müssen endlich und nichtnegativ sein.')
    if protected > personal or (personal > 0 and protected == 0):
        raise ValueError('Von positivem persönlichem Lohn ist ein positiver Teil bis zur Lohnhöhe zu schützen.')
    from_wage = min(personal - protected, cost)
    from_citizen = min(entitlement, cost - from_wage)
    paid = from_wage + from_citizen
    return dict(kosten=cost, lohnbeitrag=from_wage, buergerbeitrag=from_citizen,
                anstaltseingang=paid, lohnrest=personal-from_wage,
                geschuetzter_lohn=protected, buergerrest=entitlement-from_citizen, anstaltsrest=cost-paid,
                personenschuld=0)


def amount(source, field):
    v = Decimal(str(source[field]))
    if not v.is_finite() or v < 0:
        raise ValueError('Ungültiger Betrag für ' + field)
    return v


def institution(source):
    """Kassenrechnung für die Anstalt einschließlich ihrer Werkstatt.

    Werkstattausgaben und übrige Anstaltsausgaben müssen disjunkt sein.
    Öffentliche Aufträge erfordern eine echte Gegenbuchung beim Käufer.
    Der Wert selbst verwendeter Leistungen ist keine weitere Kasseneinnahme.
    """
    if not all(source[k].strip() for k in ('zeitraum','einheit','status')):
        raise ValueError('Zeitraum, Währung und Quellen- oder Beispielstatus sind erforderlich.')
    totals = {k:Decimal(0) for k in custody_account(0, 0, 0, 0)}
    for group in source['abrechnungsgruppen']:
        count = group['abrechnungen']
        if isinstance(count,bool) or not isinstance(count,int) or count < 0:
            raise ValueError('abrechnungen muss eine nichtnegative ganze Zahl sein.')
        row = custody_account(amount(group,'lohn_nach_abgabe'), amount(group,'persoenliche_buergerauszahlung'),
                              amount(group,'anrechenbare_haftkosten_mit_unterkunft'), amount(group,'geschuetzter_persoenlicher_lohn'))
        for key in row:
            totals[key] += count * row[key]
    workshop = source['werkstatt']
    external = amount(workshop,'verkaeufe_an_externe')
    public = amount(workshop,'verkaeufe_an_andere_oeffentliche_stellen')
    workshop_costs = amount(workshop,'ausgaben_mit_bruttoloehnen')
    other_costs = amount(source,'uebrige_anstaltsausgaben_ohne_werkstatt')
    other_income = amount(source,'sonstige_externe_einnahmen_ohne_haftkostenbeitraege')
    costs = workshop_costs + other_costs
    receipts = external + public + totals['anstaltseingang'] + other_income
    return dict(status=source['status'], zeitraum=source['zeitraum'], einheit=source['einheit'], haftkosten=totals,
                werkstatt=dict(externe_erloese=external,erloese_von_oeffentlichen_kaeufern=public,
                               ausgaben_mit_bruttoloehnen=workshop_costs,
                               kassensaldo=external+public-workshop_costs),
                gesamtanstalt=dict(ausgaben=costs, eigeneinnahmen_einschliesslich_oeffentlicher_kunden=receipts,
                                   kassenfehlbetrag_vor_zuschuss=max(0,costs-receipts),
                                   kassenueberschuss_vor_zuschuss=max(0,receipts-costs),
                                   kassendeckung_prozent=100*receipts/costs if costs else None),
                oeffentliche_gegenbuchung=dict(
                    eingang_bei_anstalt=public,ausgabe_andere_oeffentliche_kaeufer=public,
                    konsolidierter_zufluss_aus_dieser_internen_zahlung=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eingabe',type=Path)
    args = parser.parse_args()
    data=json.loads(args.eingabe.read_text(encoding='utf-8-sig'),parse_float=Decimal)
    print(json.dumps(institution(data),ensure_ascii=False,indent=2,
                     default=lambda v:format(v,'f')))


if __name__=='__main__':
    main()

