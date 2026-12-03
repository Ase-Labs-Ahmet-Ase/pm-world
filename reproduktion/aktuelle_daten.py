"""Führt aktuelle Welt- und Länderreihen mit den zwei ursprünglichen Gegenläufen zusammen."""
import argparse
import csv
import gzip
import io
import json
import math
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HIST = "H_PLUS_UMBAU_NAHRUNG_Q500_REGEL"
ZUK = "PLUS_UMBAU_NAHRUNG_Q500_REGEL"
PM = (HIST, HIST+"50", ZUK, ZUK+"50")
REF = ("KR_ROHNE", "KR_OHNE2100")
LAEUFE = (REF[0], *PM[:2], REF[1], *PM[2:])
KERN = "Rechnung/Kern_1-9-6_2026-11-24"
WELTBANK = "Rechnung/Lohnspiegel_2026-11-22/quellen/ist_bip_real.json"
WELTBANK_SHA = "7c8f64185a196bcd8de0701af1a162905a80a1995fb9b7069f3d2db73286c88f"


def sha(b):
    return sha256(b).hexdigest()


def lade(p):
    with gzip.open(p, "rt", encoding="utf8") as f:
        return json.load(f)


def csvbytes(rows):
    rows = iter(rows)
    first = next(rows)
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)
    return out.getvalue().encode("utf8")


def packe(b):
    buf = io.BytesIO()
    with gzip.GzipFile(filename="",mode="wb",fileobj=buf,mtime=0) as out:
        out.write(b)
    return buf.getvalue()


def speichern(path, b):
    path.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder)/path.name
        staged.write_bytes(b)
        os.replace(staged,path)


def jsonbytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def fordern(condition, reason):
    if not condition:
        raise ValueError(reason)


def anteil(v, nenner):
    return v/nenner if nenner else None


def normal(x):
    return math.erfc(-x/math.sqrt(2))/2


def personenzahl(v, jahr, sigma, mu):
    """Unabhängige skalare Nachrechnung beider Linien aus Gruppen, tatsächlicher Hilfe und Preisen."""
    key = str(jahr)
    alt = str(jahr-1) if str(jahr-1) in v["linie_korb"] else key
    def get(k):
        return v[k][key]
    wedges = get("sach_keil")
    einheitlich = all(math.isclose(k,1.,rel_tol=1e-5,abs_tol=1e-8) for row in wedges for k in row)
    laden = any(get("sach_linie_laden"))
    gezahlt = any(any(row) for row in get("hilfe_gruppe"))
    okal, ort, vor, gruppen = [], [], [], []
    ernaehrung_vor, ernaehrung_gruppen = [], []
    for i, (menschen, kaeufe, hilfen) in enumerate(zip(get("gruppe_menschen"), get("gruppe_real"), get("hilfe_gruppe"))):
        pop = get("pop")[i]
        fordern(len(menschen)==len(kaeufe)==len(hilfen)==7 and math.isclose(math.fsum(menschen),pop,rel_tol=1e-10), "Abweichende Bevölkerungsbasis")
        preis, s = get("price")[i], sigma[i]
        linie = (v["linie_korb"][alt][i]+v["linie_wohnen"][alt][i])/v["price"][alt][i]
        k = min(2.,max(.8,get("h_paid")[i]/max(math.fsum(kaeufe)*preis,1e-12))) if einheitlich else None
        ziel, zurueck, vorher, ziel_vor = [], [], [], []
        for g, (n, kauf, zahlung) in enumerate(zip(menschen,kaeufe,hilfen)):
            if n<=0:
                ziel.append(0.)
                zurueck.append(0.)
                vorher.append(0.)
                ziel_vor.append(0.)
                continue
            keil = k if einheitlich else wedges[i][g]
            grenze = max(1e-12,linie/(keil if laden else 1.))
            hilfe = zahlung/preis/keil/n
            eigen = max(1e-6,kauf/n-hilfe)
            def streuung(linie,basis):
                return (math.log(max(1e-12,linie))-math.log(max(1e-12,basis))+s*s/2)/s
            z = streuung(grenze,eigen)
            rohquote = normal(z)
            luecke = n*max(0.,grenze*rohquote-eigen*normal(z-s))
            gedeckt = min(1.,max(0.,hilfe*n/max(luecke,1e-12)))
            vorher.append(n*rohquote)
            zurueck.append(n*rohquote*(1.-gedeckt))
            kal = math.exp(mu[i])
            kal_vor = normal(streuung(kal,eigen))
            ziel_vor.append(n*kal_vor)
            ziel.append(n*(kal_vor*(1.-gedeckt) if gezahlt and kal<=grenze
                           else normal(streuung(kal,kauf/n))))
        okal.append(math.fsum(ziel)*pop/math.fsum(menschen))
        ort.append(math.fsum(zurueck))
        vor.append(math.fsum(vorher))
        gruppen.append(zurueck)
        ernaehrung_vor.append(math.fsum(ziel_vor))
        ernaehrung_gruppen.append(ziel)
    return okal, ort, vor, gruppen, ernaehrung_vor, ernaehrung_gruppen


# Geldwerte werden in den Roharchiven in Einheiten zu je 0,5 Milliarden WE geführt.
KONTEN = {
    "reale_erzeugung_mrd_we":("output","Reale Endproduktion; Ausgang für den BIP-Index."),
    "reale_marktkaeufe_mrd_we":("h_cons","Reale Marktkäufe der Haushalte ohne Wohninvestitionen."),
    "oeffentliche_planaufgaben_soll_mrd_we":("public_obligation","Im Landes-/Gemeindeplan veranschlagte Ausgaben."),
    "oeffentliche_planaufgaben_bezahlt_mrd_we":("public_paid","Im selben Jahr bezahlte öffentliche Planaufgaben."),
    "oeffentliche_planaufgaben_offen_mrd_we":("public_unfunded","Positive Lücke je Land aus Soll und bezahlten Planaufgaben."),
    "rentenauszahlung_offen_mrd_we":("pension_backlog","Nach der Auszahlung verbliebener Rentenrückstand als Bestand."),
    "rente_bezahlt_mrd_we":("pension","In der Jahresrechnung ausbezahlte reguläre Rente."),
    "staatseinnahmen_gebucht_mrd_we":("state_in","National gebuchte Steuereinnahmen; weitere Transfers werden separat geführt."),
    "gemeindeeinnahmen_gebucht_mrd_we":("local_in","Kommunal gebuchte Einnahmen aus der Steuerverteilung."),
    "sozialhilfe_offen_mrd_we":("sozial_fehlt","Ungedeckte Sozialhilfe im Haushaltsjahr."),
    "sozialhilfe_bezahlt_mrd_we":("sozialhilfe","Tatsächliche Sozialhilfe im Haushaltsjahr."),
    "steuereinnahmen_insgesamt_mrd_we":("taxes","Vom Modell gebuchte Steuereinnahmen vor ihrer Verteilung auf die öffentlichen Ebenen, in WE zu Jahrespreisen."),
}
PM_KONTEN = {
    "buerger_grundauszahlung_mrd_we":("b_basis","Grundauszahlung aus dem Bürgertopf."),
    "persoenliche_buergerabgabe_mrd_we":("personal_b","Persönliche Abgabe an den Bürgertopf einschließlich der diesem Topf zustehenden Obergrenzenbeträge."),
    "obergrenzenzufluss_buerger_mrd_we":("upper_b","Getrennter Obergrenzenanteil am persönlichen Bürgertopfzufluss."),
    "gewinnabgabe_mrd_we":("gewinnabgabe","Im Jahr tatsächlich gebuchte Gewinnabgabe."),
    "zusaetzliche_lohnbasis_mrd_we":("zus_lohn","Unter der Zusatzannahme registrierte bisher fehlende Lohn-Bemessungsgrundlage. Dies ist der Bruttolohn vor Abgabe."),
    "zusaetzliche_gewinnbasis_mrd_we":("zus_gewinn","Unter der Zusatzannahme registrierter bisher nicht erfasster Unternehmensgewinn als Bemessungsgrundlage."),
    "zusaetzliche_versicherergewinnbasis_mrd_we":("zus_gewinn_versicherung","Unter der Zusatzannahme zusätzlich erfasster Versicherergewinn."),
    "buergerreserve_jahresbeginn_mrd_we":("br_open","Bürgerreserve zu Beginn des Jahres."),
    "buergerreserve_jahresende_mrd_we":("br","Bürgerreserve am Jahresende."),
    "buergerreserve_ziel_mrd_we":("b_polster_ziel","Dreimonatsziel für die Bürgerreserve."),
    "allgemeine_staatshilfe_endbuchung_mrd_we":("b04_ist","Tatsächlich aus dem Bürgertopf geleistete allgemeine Staatshilfe."),
    "allgemeine_staatshilfe_vorlauf_mrd_we":("b04_vorlauf","Allgemeine Hilfe im Kontrolljahr mit B-04 und ohne gemeinsame Zusatzpunkte."),
    "nationaler_finanzbedarf_vor_3p_mrd_we":("s3_staat_luecke","Nationale belegte Finanzierungslücke nach allgemeiner Hilfe, vor Zusatzpunkten."),
    "nationaler_finanzbedarf_nach_3p_mrd_we":("s3_staat_nachher","Nationale Restlücke des gesonderten Jahresabschlusses nach Abrechnung."),
    "renten_finanzbedarf_vor_3p_mrd_we":("s3_rente_luecke","Rentenfinanzierungslücke nach allgemeiner Hilfe vor Zusatzpunkten."),
    "renten_finanzbedarf_nach_3p_mrd_we":("s3_rente_nachher","Rentenfinanzierungsbedarf des Abschlusses nach Abrechnung."),
    "staat_3p_brutto_mrd_we":("s3_staat_ein","Dem nationalen Zweckkonto zugeteilte Mittel."),
    "staat_3p_rueckgabe_mrd_we":("s3_staat_rueck","Vom nationalen Zweckkonto ungenutzt zum Bürgertopf zurückgegeben."),
    "rente_3p_brutto_mrd_we":("s3_rente_ein","Dem Rentenzweckkonto anteilig zugeteilt."),
    "rente_3p_rueckgabe_mrd_we":("s3_rente_rueck","Vom Rentenzweckkonto ungenutzt zurückgegeben."),
    "zweckkasse_nachgezahlter_staatslohn_mrd_we":("s3_zweck_lohn","Zusätzlich geleisteter, zuvor ungedeckter nationaler Lohn."),
    "zweckkasse_zivile_leistungen_mrd_we":("s3_zweck_zivil","Tatsächlich zusätzlich bezahlte zivile Leistungen."),
    "zweckkasse_nationale_leistungen_mrd_we":("s3_zweck_national","Zusätzlich gelieferte, bezahlte nationale Leistungen."),
    "zweckkasse_infrastruktur_mrd_we":("s3_zweck_infrastruktur","Zusätzlich gelieferte und bezahlte inländische Infrastruktur."),
    "zweckkasse_umstellung_mrd_we":("s3_zweck_umbau","Tatsächlich bezahlte zusätzliche zivile Umstellungsleistungen."),
    "altliefervertraege_endbestand_mrd_we":("old_contract_end","Ungeklärte alte Militärlieferverträge, einzelvertraglich zur Prüfung vorgemerkt. Bestand."),
    "militaer_neukauf_mrd_we":("defense","Direkte tatsächliche militärische Neubeschaffung ab Reformbeginn."),
    "zivile_leistungen_mit_sozialen_zuschuessen_mrd_we":("civil","Gemischtes ziviles Leistungsbudget einschließlich Sozialzuschüssen."),
    "s08_waren_brutto_mrd_we":("s08_waren_brutto","Tatsächlich erhobener optionaler Warenzuschlag vor Erstattungen."),
    "s08_erstattung_mrd_we":("s08_erstattung","Tatsächliche Erstattungen auf den Warenzuschlag."),
    "s08_staat_mrd_we":("s08_staat","Warenzuschlag nach Erstattungen, nationale Nettoeinnahme."),
    "s08_grund_brutto_mrd_we":("s08_grund_brutto","Zusätzliche tatsächlich erhobene Grundabgabe vor Weiterleitung."),
    "s08_gemeinde_mrd_we":("s08_gemeinde","Tatsächlich an die Gemeinden weitergeleiteter Anteil der zusätzlichen Grundabgabe."),
    "s08_umbau_zurueckgestellt_mrd_we":("s08_umbau_ruht","Unter der Schutzregel zurückgestellter optionaler ziviler Umbau, jährlicher Bedarfswert zu Modellpreisen."),
    "s08_umbau_bestellungen_mrd_we":("s08_umbau_bestellt","Tatsächliches nationales Bestellbudget für die zivile Umstellung."),
    "s08_umbau_lieferung_real_mrd_we":("s08_umbau_geliefert","Gelieferte zivile Umbauproduktion, bewertet zu konstanten Modellpreisen."),
    "s08_umbau_bezahlt_mrd_we":("s08_umbau_bezahlt","Tatsächlich für zivile Umbauleistungen bezahlter Rechnungsbetrag."),
    "s08_stadt_vortrag_anfang_real_mrd_we":("s08_stadt_anfang","Anfangsbestand aufgeschobener gemeinsamer Vorhaben in konstanten Modellpreisen."),
    "s08_stadt_vortrag_zugang_real_mrd_we":("s08_stadt_neu","Neu aufgeschobene Jahresleistung gemeinsamer Vorhaben in konstanten Modellpreisen."),
    "s08_stadt_vortrag_abgang_real_mrd_we":("s08_stadt_ab","Im Jahr erfüllter Anteil des zuvor aufgeschobenen Vorhabens in konstanten Modellpreisen."),
    "s08_stadt_vortrag_ende_real_mrd_we":("s08_stadt_ende","Offener Bestand aufgeschobener gemeinsamer Vorhaben am Jahresende in konstanten Modellpreisen."),
    "s08_stadt_bestellungen_mrd_we":("s08_stadt_bestellt","Tatsächliches Bestellbudget gemeinsamer Stadtvorhaben am Empfängerort."),
    "s08_stadt_bezahlt_mrd_we":("s08_stadt_bezahlt","Tatsächlich für gemeinsame Stadtvorhaben gezahlte Beträge am Empfängerort."),
}
# Öffentliche Kontrollfelder der kommunalen Stufen; Geldflüsse/Bestände wie oben /2.
PM_KONTEN.update({
    'stadt_3p_brutto_mrd_we': ('st2_3p_stadt', 'Im Jahr aus den dauerhaften drei Punkten an die Stadtkasse abgeführter Bruttozufluss.'),
    'buerger_erstverteilung_mrd_we': ('s3_buerger_erstverteilung', 'Reguläre Bürgererstverteilung nach allen drei Punkte-Empfängern.'),
    'stadt_infrastruktur_soll_mrd_we': ('st2_stadt_soll', 'Geplanter kommunaler Anteil der öffentlichen Investitionen.'),
    'stadt_infrastruktur_bezahlt_mrd_we': ('st2_stadt_bezahlt', 'Nach Lieferungsrückgaben tatsächlich bezahlter kommunaler Investitionsanteil.'),
    'stadt_infrastruktur_offen_mrd_we': ('st2_stadt_offen', 'Positive Lücke des kommunalen Investitionsanteils.'),
    'stadt_gebuehren_mrd_we': ('st2_stadt_geb', 'Tatsächlich von Haushalten an die Stadt gezahlte Gebühren.'),
    'stadt_ueberschuss_buergertopf_mrd_we': ('st2_stadt_ueberschuss', 'Tatsächlicher kommunaler Überschussrückfluss an den Bürgertopf.'),
    'stadt_wohnungsbau_bezahlt_mrd_we': ('st2_bau_bezahlt', 'Tatsächlich bezahlter städtischer Wohnungsbau nach Nichtlieferungsrückgaben.'),
    'stadt_wohnungen_bestand_mrd_we': ('st2_wohnungen', 'Städtischer Wohnungsbestand bewertet zu Preisen des Abschlussjahres; Bestand, kein Jahresfluss.'),
    'stadt_mieteinnahmen_mrd_we': ('st2_miete', 'Im Jahr an die Stadt geflossene modellierte Mieten.'),
    'stadt_3p_rueckgabe_mrd_we': ('st2_3p_rueck', 'Ungenutzte Drei-Punkte-Mittel an den Bürgertopf nach Erreichen des Wohnungsziels.'),
    'stadt_zweckvorrat_anfang_mrd_we': ('st2_vorrat_anfang', 'Zweckvorrat zu Jahresbeginn vor sämtlichen Drei-Punkte-Zuflüssen; Bestand.'),
    'stadt_zweckvorrat_neu_mrd_we': ('st2_vorrat_neu', 'Sämtliche Zugänge des Jahres in den kommunalen Drei-Punkte-Zweckvorrat.'),
    'stadt_zweckvorrat_infrastruktur_mrd_we': ('st2_vorrat_infrastruktur', 'Tatsächlicher Verbrauch des Zweckvorrats für vorrangige Infrastruktur nach Rückgaben.'),
    'stadt_zweckvorrat_wohnen_mrd_we': ('st2_vorrat_wohnen', 'Tatsächlicher Verbrauch des Zweckvorrats für Wohnungsbau nach Infrastruktur.'),
    'stadt_zweckvorrat_anpassung_mrd_we': ('st2_vorrat_anpassung', 'Separat ausgewiesene Kürzung des Zweckvorrats auf vorhandene Liquidität; kein zusätzlicher Geldfluss.'),
    'stadt_zweckvorrat_ende_mrd_we': ('st2_vorrat', 'Am Jahresende geführter Zweckvorrat; Bestand.'),
    'stadtbetriebe_anlage_mrd_we': ('st3_inv', 'Von den Eigentümerstädten im Jahr bereitgestelltes Eigenkapital vor Rückgaben.'),
    'stadtbetriebe_anlage_ausland_mrd_we': ('st3_inv_aussen', 'Im Ausland angelegter Teil dieses vorgesehenen kommunalen Eigenkapitals.'),
    'stadtbetriebe_bezahlt_mrd_we': ('st3_bezahlt', 'Von den Eigentümerstädten nach Rückgaben tatsächlich für Anlagen eingesetztes Eigenkapital.'),
    'stadtbetriebe_rueckgabe_mrd_we': ('st3_rueck', 'An die finanzierenden Eigentümerstädte zurückgezahltes nicht eingesetztes Eigenkapital.'),
    'stadtbetriebe_zufluss_ziel_mrd_we': ('st3_inj_land', 'Eigenkapitalzufuhr aller Städte an Betriebe im Empfängerland vor Rückgaben.'),
    'stadtbetriebe_rueckgabe_ziel_mrd_we': ('st3_rueck_land', 'Von Betrieben im Empfängerland an die Eigentümerstädte zurückgegebenes Eigenkapital.'),
    'stadtbetriebe_anlagen_bezahlt_mrd_we': ('st3_anlagen_bezahlt', 'Kommunal finanzierter Teil der tatsächlich bezahlten Betriebsanlagen im Empfängerland.'),
    'betriebsanlagen_insgesamt_bezahlt_mrd_we': ('st3_anlagen_gesamt', 'Alle im Empfängerland tatsächlich bezahlten Betriebsanlagen, sämtliche Finanzierungsquellen.'),
    'stadtbetriebe_anlagenbudget_mrd_we': ('st3_anlagen_budget', 'Ursprünglich autorisiertes Anlagenbudget mit kommunaler Finanzierung vor dem Terminablauf.'),
    'stadtbetriebe_neues_kapital_real_mrd_we': ('st3_kapital_neu', 'Neuer realer kommunaler Anlagenbestand im Empfängerland vor Abschreibung; konstante Modellpreise.'),
    'stadtbetriebe_dividende_eigentum_mrd_we': ('st3_div', 'An Eigentümerstädte geflossene Dividenden, einschließlich Beteiligungen im Ausland.'),
    'stadtbetriebe_dividende_ziel_mrd_we': ('st3_div_land', 'Von Betrieben im Empfängerland an kommunale Eigentümer ausgeschüttete Dividenden.'),
    'stadtbetriebe_kapital_eigentum_mrd_we': ('st3_kapital', 'Bestand der Kapitalanteile aus Sicht der Eigentümerstädte, zu Ziel-Land-Preisen des Jahres.'),
    'stadtbetriebe_kapital_ziel_mrd_we': ('st3_kapital_land', 'Kommunaler Kapitalbestand der Betriebe im Empfängerland zu Jahrespreisen.'),
    'stadtbetriebe_freier_zuwachs_mrd_we': ('st3_frei', 'Für die Anlageberechnung verfügbarer kommunaler Kassenzuwachs vor Anlagequote und Kapazitätsgrenzen.'),
    'stadtbetriebe_grenzsaldo_mrd_we': ('st3_grenz', 'Nettozufluss des Empfängerlands aus kommunalem Eigenkapital, Rückgaben und Dividenden; kann negativ sein.'),
})

FELDER = {
    "dreipunkte_bemessungsgrundlage_mrd_we":"Gesamte reguläre Bemessungsgrundlage einschließlich später Einkünfte des Jahres; Bezugsgröße der stets erhobenen drei Punkte.",
    "lauf":"Eindeutige Kennung eines gespeicherten Modellpfades.",
    "rolle":"OHNE, PM0 oder PM50. PM50 erfasst im Modell die Hälfte der jeweils zusätzlich erreichbaren verbleibenden Basis.",
    "zeitraum":"historisch = 2006–2024, zukunft = 2027–2100. Beide sind nachgerechnete Modellzeiträume.",
    "vergleich_ohne":"Eindeutige Ohne-PM-Reihe desselben Zeitfensters.",
    "jahr":"Jahr des Modellabschlusses.", "land":"ISO3-Code im konstanten Modellkreis.",
    "laenderzahl":"Zahl der berücksichtigten Modellländer.", "nennerjahr":"Startjahr der Vergleichswelt ohne PM.",
    "nenner_reale_erzeugung_ohne_mrd_we":"Physische Produktion der jeweiligen Vergleichswelt ohne PM im Startjahr, in Milliarden WE.",
    "output_index_ohne_start_100":"100 × Produktion im Modelljahr / Produktion im Startjahr ohne PM. Beim Land ist der Nenner die eigene Landesproduktion.",
    "bevoelkerung_mio":"Modellierte Bevölkerung in Millionen.",
    "reale_marktkaeufe_we_pro_person":"Reale Haushaltskäufe pro Person in WE. Weltwert aus Summen der Käufe und Menschen.",
    "unter_kalibrierter_kaufkraftgrenze_zielhilfe_mio":"Modellschätzung in Millionen mit zu geringer Kaufkraft für ausreichende Ernährung nach gezielter Hilfe. Für die S-08-Sperre zählt ihr ungerundeter Anteil an der Bevölkerung des Landes im Vorjahr. Die Ernährungsgrenze ist je Land an Ernährungserhebungen kalibriert.",
    "personen_unter_oertlicher_sicherungslinie_mio":"Modellschätzung in Millionen nach gezielter Hilfe an der lokalen Warenkorb- und Wohnkostenlinie. OHNE führt keine solche PM-Sicherungslinie; das Feld bleibt leer.",
    "personen_vor_gezielter_hilfe_unter_oertlicher_linie_mio":"Modellschätzung in Millionen vor gezielter Hilfe an derselben örtlichen Sicherungslinie. In OHNE ohne festgelegte örtliche Modelllinie leer.",
    "unter_oertlicher_linie_je_1000":"1.000 × Menschen unter der gesonderten örtlichen Warenkorb- und Wohnkostenlinie / Bevölkerungszahl im selben Jahr. Beschreibender Vergleichswert.",
    "s08_gesperrte_traeger":"Zahl nationaler Träger mit S-08-Sperre. Ab einschließlich 1 von 500 (0,2 %) im vorigen Abschluss gilt die Sperre, darunter ist der jeweils zulässige Zuschlag ungestaffelt freigegeben. Die erste Periode ohne vergleichbar gemessenen Vorjahreswert ist vorsorglich gesperrt.",
    "s08_vorjahr_verfuegbare_traeger":"Anzahl nationaler Modellträger mit gemessener S-08-Vorjahresquote. Fehlende Messung ergibt 0 verfügbare Länder.",
    "fehlbetrag_dreimonatsziel_vorjahresende_mrd_we":"Summe der positiven Lücken zwischen neuem Ziel und beobachtetem Vorjahresendbestand. Im ersten Jahr unbekannt.",
    "laender_unter_dreimonatsziel_am_jahresbeginn":"Länder mit positiver Differenz zwischen neuem Dreimonatsziel und Vorjahresendbestand (Toleranz 1e-8 Rohgeldeinheiten).",
    "gemeinsame_ansprueche_3p":"Länder mit gleichzeitig positivem Renten- und Staatsbedarf vor dem gemeinsamen Eingriff (Toleranz 1e-8 Rohgeldeinheiten).",
    "staat_3p_netto_mrd_we":"Nationale Zuteilung minus Rückgabe nach tatsächlicher Leistung.",
    "rente_3p_netto_mrd_we":"Rentenzuteilung minus Rückgabe.",
    **{out:meaning for out,(_,meaning) in {**KONTEN,**PM_KONTEN}.items()},
}


def laufdaten(raw, ref, kal):
    name = raw["name"]
    pm = name in PM
    hist = name==REF[0] or name.startswith("H_")
    jahre = range(2006,2025) if hist else range(2027,2101)
    basis = ref["werte"]["output"][str(jahre.start)]
    codes = raw["codes"]
    fordern(name in LAEUFE and len(codes)==len(set(codes))==193 and codes==ref["codes"] and min(basis)>0,"Unpassende Länder oder Startgewichte")
    v = raw["werte"]
    if pm:
        required_city={'st2_vorrat_anfang','st2_vorrat_neu','st2_vorrat_infrastruktur','st2_vorrat_wohnen','st2_vorrat_anpassung','st3_inj_land','st3_rueck_land','st3_anlagen_bezahlt','st3_anlagen_gesamt','st3_anlagen_budget','st3_kapital_neu'}
        fordern(required_city<=set(v), 'Die neuen kommunalen Kontrollfelder fehlen; alte Roharchive dürfen nicht als korrigierte Reihe exportiert werden.')
        settings=raw["einstellungen"]
        fordern(settings.get("s08_nenner")==500 and not settings.get("s08_gleich_frei") and not settings.get("s08_start_frei")
                and float(settings.get("hist_q",-1))==(.5 if name.endswith("50") else 0.),
                "Falsche Schwelle, Grenz-, Erstjahres- oder Erfassungskonvention")
    rate = kal["rueck" if hist else "voraus"]["mu"]
    sigma = kal["sigma_land"]
    laender, welt = [], []
    for y in jahre:
        j = str(y)
        def werte(k):
            return v[k][j]
        kalt, ort, vor, gruppe, ernaehrung_vor, ernaehrung_gruppen = personenzahl(v,y,sigma,rate)
        if pm:
            for i in range(len(codes)):
                n = werte("pop")[i]
                fordern(werte("s08_schwellen_nenner")[i]==500 and not werte("s08_gleich_frei")[i]
                         and math.isclose(kalt[i],n*werte("s08_quote")[i],abs_tol=5e-9,rel_tol=5e-11)
                         and math.isclose(ernaehrung_vor[i],n*werte("s08_vor_hilfe")[i],abs_tol=5e-9,rel_tol=5e-11)
                         and math.isclose(ort[i],n*werte("s08_quote_breit")[i],abs_tol=5e-9,rel_tol=5e-11)
                         and math.isclose(vor[i],n*werte("s08_vor_hilfe_breit")[i],abs_tol=5e-9,rel_tol=5e-11)
                         and math.isclose(math.exp(rate[i]),werte("s08_linie_ernaehrung")[i],abs_tol=1e-10,rel_tol=1e-12)
                         and all(math.isclose(a,b,abs_tol=5e-9,rel_tol=5e-11) for a,b in zip(gruppe[i],werte("s08_gruppen_breit")[i]))
                         and all(math.isclose(a,b,abs_tol=5e-9,rel_tol=5e-11) for a,b in zip(ernaehrung_gruppen[i],werte("s08_gruppen")[i])),
                         f"Abweichende rohe S-08-Personenzahl {name} {codes[i]} {y}")
        pop = werte("pop")
        meta = {"lauf":name,"rolle":"OHNE" if not pm else "PM50" if name.endswith("50") else "PM0",
                "zeitraum":"historisch" if hist else "zukunft","vergleich_ohne":ref["name"],"jahr":y}
        if not pm:
            fordern(all(k==0 and w==0 for k,w in zip(werte("linie_korb"),werte("linie_wohnen"))),
                    "Eine referenzseitige örtliche Sicherungslinie ist neu zu beurteilen")
        fields = {"bevoelkerung_mio":pop,"unter_kalibrierter_kaufkraftgrenze_zielhilfe_mio":kalt,
                  "personen_unter_oertlicher_sicherungslinie_mio":ort if pm else None,
                  "personen_vor_gezielter_hilfe_unter_oertlicher_linie_mio":vor if pm else None}
        for label, (rawkey,_) in {**KONTEN,**PM_KONTEN}.items():
            fields[label]=[x/2 for x in werte(rawkey)] if rawkey in v and (pm or label in KONTEN) else None
        fields["dreipunkte_bemessungsgrundlage_mrd_we"]=[sum(xs)/2 for xs in zip(werte("s3_basis"),werte("s3_basis_spaet1"),werte("s3_basis_spaet2"))] if pm else None
        for label,k in (("staat","s3_staat"),("rente","s3_rente")):
            fields[label+"_3p_netto_mrd_we"]=[(a-b)/2 for a,b in zip(werte(k+"_ein"),werte(k+"_rueck"))] if pm else None
        fields["gemeinsame_ansprueche_3p"]=[int(min(a,b)>1e-8) for a,b in zip(werte("s3_rente_luecke"),werte("s3_staat_luecke"))] if pm else None
        fields["s08_gesperrte_traeger"]=[int(not bool(z)) for z in werte("s08_frei")] if pm else None
        fields["s08_vorjahr_verfuegbare_traeger"]=[int(z>=0) for z in werte("s08_vorjahr")] if pm else None
        alter = str(y-1)
        deckung = [max(0,g-b) for g,b in zip(werte("b_polster_ziel"),v["br"][alter])] if pm and alter in v["br"] else None
        fields["fehlbetrag_dreimonatsziel_vorjahresende_mrd_we"]=[x/2 for x in deckung] if deckung is not None else None
        fields["laender_unter_dreimonatsziel_am_jahresbeginn"]=[int(x>1e-8) for x in deckung] if deckung is not None else None
        def make(i):
            data={k:(None if values is None else math.fsum(values) if i is None else values[i]) for k,values in fields.items()}
            den = math.fsum(basis)/2 if i is None else basis[i]/2
            data.update(unter_oertlicher_linie_je_1000=1000*data["personen_unter_oertlicher_sicherungslinie_mio"]/data["bevoelkerung_mio"] if pm else None,
                        reale_marktkaeufe_we_pro_person=1000*data["reale_marktkaeufe_mrd_we"]/data["bevoelkerung_mio"])
            context = {"laenderzahl":len(codes)} if i is None else {"land":codes[i]}
            row=dict(**meta,**context,nennerjahr=jahre.start,nenner_reale_erzeugung_ohne_mrd_we=den,
                     output_index_ohne_start_100=100*data["reale_erzeugung_mrd_we"]/den,**data)
            fordern(all(k in FELDER for k in row),"Fehlende Spaltendokumentation")
            return row
        welt.append(make(None))
        laender.extend(make(i) for i in range(len(codes)))
    return welt,laender


def panel(wb, ohne, modelle):
    fordern(sha(wb)==WELTBANK_SHA,"Abweichende World-Bank-Eingabe")
    meta, records=json.loads(wb)
    codes=ohne["codes"]
    beob={}
    for rec in records:
        iso=rec["countryiso3code"]; jahr=int(rec["date"])
        fordern(rec["indicator"]["id"]=="NY.GDP.MKTP.KD","Abweichender Weltbankindikator")
        if iso in codes and rec["value"] is not None:
            land=beob.setdefault(iso,{})
            fordern(jahr not in land,"Doppelte Länderbeobachtung")
            land[jahr]=rec["value"]
    jahre=range(2006,2025)
    kreis=[(i,iso) for i,iso in enumerate(codes) if all(beob.get(iso,{}).get(y,0)>0 for y in jahre)]
    fordern(len(kreis)==185 and len(codes)==193 and set(modelle)==set(PM[:2]),"Unerwartete feste Stichprobe")
    x=math.fsum(beob[c][2006] for _,c in kreis)
    ref=ohne["werte"]["output"]
    def index(serie, nenner, jahr):
        return 100*math.fsum(beob[iso][2006]/x*serie[str(jahr)][i]/nenner["2006"][i] for i,iso in kreis)
    rows=[]
    for y in jahre:
        row={"jahr":y,"laender":len(kreis),"beobachtet_2006_100":100*math.fsum(beob[c][y] for _,c in kreis)/x,
             "ohne_pm_mit_beobachteten_startgewichten":index(ref,ref,y)}
        for lauf,col in zip(PM[:2],("pm_grund","pm_erfassung50")):
            serie=modelle[lauf]
            row[col+"_mit_beobachteten_startgewichten"]=index(serie,serie,y)
            row[col+"_mit_beobachteten_startgewichten_auf_ohne_pm_2006"]=index(serie,ref,y)
        rows.append({k:f"{val:.10f}" if isinstance(val,float) else val for k,val in row.items()})
    gewicht=[{"land":iso,"bip_2006_konstante_usd_2015":beob[iso][2006],"gewicht_2006":beob[iso][2006]/x} for _,iso in kreis]
    return rows,gewicht,{"weltbank_indikator":"NY.GDP.MKTP.KD","weltbank_datenstand":meta["lastupdated"],
        "quelle_sha256":WELTBANK_SHA,"laenderzahl":185,"ausgeschlossene_modelllaender":sorted(set(codes)-{iso for _,iso in kreis}),
        "beobachtetes_bip_2006_konstante_usd_2015":x,"unterschied":"193er Index mit modellierten Ländergrößen und gemeinsamem Startnenner ohne PM. Das 185er Panel verwendet in sämtlichen Jahren und Varianten dieselben beobachteten Gewichte von 2006. Seine Hauptspalten normieren jeden Landespfad auf den eigenen 2006er Wert. Die letzten beiden Spalten teilen die beiden PM-Pfade durch den Landesstart ohne PM."}


def bauen(basis, laeufe, ziel, namen):
    kal=json.loads((basis/KERN/"daten/grundbedarf_land.json").read_bytes())
    world=[]; hashes={}; modelle={};refhist=None
    for name in namen:
        hist=name in (REF[0],*PM[:2])
        refname=REF[0 if hist else 1]
        refpath=basis/KERN/"laeufe"/(refname+".json.gz")
        ref=lade(refpath)
        path=refpath if name==refname else laeufe/(name+".json.gz")
        raw=ref if name==refname else lade(path)
        fordern(raw["name"]==name and ref["name"]==refname,"Falscher Lauf im Archiv")
        w,c=laufdaten(raw,ref,kal)
        world.extend(w)
        hashes[name]={"roh_sha256":sha(path.read_bytes()),"roh_inhalt_sha256":sha(gzip.decompress(path.read_bytes())),"vergleich_ohne":refname,"laender":193,"jahre":len(w),"laenderjahre":len(c)}
        speichern(ziel/"laender"/(name+".csv.gz"),packe(csvbytes(c)))
        if hist:
            refhist= {"codes":ref["codes"],"werte":{"output":ref["werte"]["output"]}}
            if name in PM[:2]:
                modelle[name]=raw["werte"]["output"]
        del raw,ref,c
    speichern(ziel/"welt.csv",csvbytes(world))
    speichern(ziel/"felder.json",jsonbytes({"felder":FELDER,"datenformat":"UTF-8, Spalten durch Komma, Dezimalpunkt. Leeres Feld = im gespeicherten Lauf nicht erhoben bzw. auf ihn nicht anwendbar. Eine numerische Null ist eine vorhandene Messung.","bip_und_kaufkraft":"Reale modellierte Mengen in WE referenzieren den jeweiligen Modellstart. Abgaben, Reserven und gebuchte Leistungen stehen in WE des Abrechnungsjahres. Menschen-Schätzungen stammen aus sieben Gruppen mit kalibrierter Streuung. Keine Mikrodatenbeobachtung."}))
    panno=None
    if set(PM[:2])<=set(namen):
        rows,gew,panno=panel((basis/WELTBANK).read_bytes(),refhist,modelle)
        speichern(ziel/"vergleich185.csv",csvbytes(rows))
        speichern(ziel/"gewichte185.csv",csvbytes(gew))
    return {"rohquellen":hashes,"panel185":panno,"weltjahre":len(world),
            "laenderjahre":sum(dt["laenderjahre"] for dt in hashes.values())}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--basis",required=True,type=Path,help="Entpackter Originalordner PM_World_1-9-7 mit beiden OHNE-Archiven.")
    cli.add_argument("--laeufe",required=True,type=Path,help="Verzeichnis der vier abgeschlossenen Personen-S08-Archive.")
    cli.add_argument("--ausgabe",required=True,type=Path)
    cli.add_argument("--namen",nargs="+",choices=LAEUFE,default=list(LAEUFE))
    args=cli.parse_args()
    fordern(len(set(args.namen))==len(args.namen),"Lauf mehrfach gewählt")
    beleg=bauen(args.basis,args.laeufe,args.ausgabe,args.namen)
    speichern(args.ausgabe/"eingaben.json",jsonbytes(beleg))
    print(f"{beleg['weltjahre']} Welt- und {beleg['laenderjahre']} Länderjahre erstellt.")
