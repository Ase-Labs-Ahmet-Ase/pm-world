"""N6: freiwillige Anlage aus städtischer Liquidität. Eine abgeschlossene Periode je Lauf."""
import argparse
import copy
import json
from pathlib import Path


def geld(wert):
    if type(wert) is not int or wert < 0:
        raise ValueError("Geldbeträge in nichtnegativen ganzen Untereinheiten angeben.")
    return wert


def abrechnen(daten):
    """Erstellt aus vollständigem Periodenanfang und geprüften Belegen ein neues Schlussjournal."""
    fonds = {}
    for f in daten["fonds"]:
        ort = f["stadt"]
        if not ort or ort in fonds:
            raise ValueError("Jeder Stadtfonds benötigt eine eindeutige Stadtkennung.")
        anfang = geld(f["kasse"])
        faellig = geld(f["offene_faellige_verpflichtungen"])
        reserve = geld(f["pflichtreserve"])
        frei = max(0, anfang - faellig - reserve)
        fonds[ort] = dict(land=f["land"], anfang=anfang, faellig=faellig, pflichtreserve=reserve,
                          ueberschuss=frei, aussenlimit=frei//3, innen=0, aussen=0, ende=anfang)
    empfaenger = {k: geld(v) for k,v in daten["empfaengerkonten"].items()}
    glaeubiger_start = sum(empfaenger.values())
    projekte = {}
    for p in daten["projekte"]:
        pid = p["id"]
        if not pid or pid in projekte or not p["stadt"] or not p["land"] or p["empfaenger"] not in empfaenger:
            raise ValueError("Projekt-ID, Ort, Land und Empfängerkonto müssen eindeutig zuordenbar sein.")
        offen = geld(p["belegte_istlieferung_unbezahlt"])
        projekte[pid] = dict(p, rest=offen)
    journal, belege, vermoegen = [], set(), {}
    for w in daten["freiwillige_auftraege"]:
        beleg, ort, pid = w["beleg"], w["fonds"], w["projekt"]
        if not beleg or beleg in belege:
            raise ValueError("Doppelter oder fehlender Zahlungsbeleg")
        belege.add(beleg)
        f, p = fonds[ort], projekte[pid]
        angebot = geld(w["genehmigter_maximalbetrag"])
        if ort == p["stadt"] and f["land"] != p["land"]:
            raise ValueError("Widerspruch zwischen Orts- und Landeskennung")
        richtung = "innen" if ort == p["stadt"] else "aussen"
        frei = f["ueberschuss"] - f["innen"] - f["aussen"]
        limit = frei if richtung=="innen" else min(frei, f["aussenlimit"]-f["aussen"])
        # EIG-Prüfung ist ein eigenständiger Nachweis des Registers. Die Anlagequote
        # ist keine Eigentumsquote. Ungeklärte Rechte werden nicht erworben.
        if p["eignung_geprueft"] is not True or p["eig02_status"] not in ("geprueft", "nicht_anwendbar"):
            betrag = 0
        else:
            betrag = min(angebot, p["rest"], limit)
        if betrag:
            f[richtung] += betrag
            f["ende"] -= betrag
            p["rest"] -= betrag
            empfaenger[p["empfaenger"]] += betrag
            key = (ort, pid)
            vermoegen[key] = vermoegen.get(key,0) + betrag
        journal.append(dict(beleg=beleg, fonds=ort, projekt=pid, projektort=p["stadt"], richtung=richtung,
                            grenzueberschreitend=f["land"]!=p["land"], genehmigt=angebot,
                            zahlung=betrag, empfaenger=p["empfaenger"], eig02=p["eig02_status"]))
    gebucht = sum(x["zahlung"] for x in journal)
    assert sum(a["anfang"]-a["ende"] for a in fonds.values()) == sum(empfaenger.values())-glaeubiger_start == gebucht == sum(vermoegen.values())
    for f in fonds.values():
        assert f["aussen"] <= f["aussenlimit"] and f["innen"]+f["aussen"] <= f["ueberschuss"]
        assert f["ende"] >= min(f["anfang"], f["faellig"]+f["pflichtreserve"])
    return dict(periode=daten["periode"],waehrungsuntereinheit=daten["waehrungsuntereinheit"],fonds=fonds,
                empfaengerkonten=empfaenger,journal=journal,bezahlte_anlagekosten=[
                    dict(fonds=f,projekt=p,anschaffungskosten=v) for (f,p),v in vermoegen.items()],
                offene_lieferrechnungen={k:p["rest"] for k,p in projekte.items()},
                geldgeber_an_empfaenger=gebucht)


def pruefen():
    hier = Path(__file__).parent
    d = json.loads((hier/"beispiel.json").read_text(encoding="utf8"))
    def teste(x, innen, aussen, ende):
        result = abrechnen(x)
        f = result["fonds"]["DE-WUE"]
        assert (f["innen"],f["aussen"],f["ende"]) == (innen,aussen,ende)
        return result
    r = teste(d,60,30,60)
    assert r["journal"][0]["richtung"]=="aussen" and not r["journal"][0]["grenzueberschreitend"]
    x=copy.deepcopy(d);x["freiwillige_auftraege"]=x["freiwillige_auftraege"][1:];teste(x,90,0,60)
    x=copy.deepcopy(d);x["projekte"][1]["belegte_istlieferung_unbezahlt"]=0;teste(x,0,30,120)
    x=copy.deepcopy(d);x["freiwillige_auftraege"]=[];teste(x,0,0,150)
    x=copy.deepcopy(d);x["fonds"][0]["pflichtreserve"]=200;teste(x,0,0,150)
    x=copy.deepcopy(d);x["projekte"][0]["eig02_status"]="offen";teste(x,90,0,60)
    x=copy.deepcopy(d);x["fonds"][0]["kasse"]=62;teste(x,2,0,60)
    x=copy.deepcopy(d);x["projekte"][0]["belegte_istlieferung_unbezahlt"]=8;teste(x,82,8,60)
    x=copy.deepcopy(d);x["freiwillige_auftraege"]*=2
    try: abrechnen(x)
    except ValueError: pass
    else: raise AssertionError("Doppelbeleg nicht erkannt")
    return 9


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("eingabe",type=Path,nargs="?")
    ap.add_argument("--test",action="store_true")
    args=ap.parse_args()
    if args.test:
        print(f"{pruefen()} Kontrollen bestanden.")
    elif args.eingabe:
        print(json.dumps(abrechnen(json.loads(args.eingabe.read_text(encoding="utf8"))),ensure_ascii=False,indent=2))
    else:
        ap.error("Eingabedatei oder --test benötigt.")
