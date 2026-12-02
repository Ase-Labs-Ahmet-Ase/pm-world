"""Abrechnung einer eindeutig bezeichneten, freiwilligen Anlagetranche über mehrere Zahltermine."""
import argparse
import copy
import json
from pathlib import Path
from fonds_anschluss import geld


def fortschreiben(daten, vortrag=None):
    """Eine Fonds-Stadt, eine belegte freie Tranche, beliebig viele buchhalterische Folgetermine."""
    ort, tranche = daten["fonds"], daten["tranche"]
    if not ort or not tranche or not daten["land"]:
        raise ValueError("Stadt, Land und eindeutige Tranche erforderlich")
    s = copy.deepcopy(vortrag)
    if s is None:
        kasse = geld(daten["kasse_anfang"])
        basis = max(0,kasse-geld(daten["faellig"])-geld(daten["pflichtreserve"]))
        s = dict(fonds=ort,land=daten["land"],tranche=tranche,basis=basis,kasse=kasse,
                 ausgegeben=0,aussen=0,zahlbelege=[],forderungen={},konten={},aktiva={},anteilsregister={})
    elif (s["fonds"],s["land"],s["tranche"]) != (ort,daten["land"],tranche):
        raise ValueError("Unzulässige Neubewertung oder anderer Eröffnungsvortrag")
    elif "kasse_anfang" in daten:
        raise ValueError("Folgebuchungen müssen den Schlusssaldo übernehmen.")
    frei = max(0,s["kasse"]-geld(daten["faellig"])-geld(daten["pflichtreserve"]))
    journal=[]
    for x in daten["auftraege"]:
        zahl, fid = x["zahlbeleg"], x["forderung"]
        if not zahl or not fid or zahl in s["zahlbelege"]:
            raise ValueError("Fehlender oder bereits verarbeiteter Zahlungsbeleg")
        s["zahlbelege"].append(zahl)
        art = x["zahlungsgrund"]
        if art not in ("lieferrechnung","kapitalzeichnung"):
            raise ValueError("Unbekannte Forderungsart")
        if not x["projektort"] or not x["projektland"] or not x["empfaenger"]:
            raise ValueError("Ort, Land und Zahlungsempfänger erforderlich")
        if x["projektort"]==ort and x["projektland"] != daten["land"]:
            raise ValueError("Widerspruch zwischen Orts- und Landeskennung")
        claim = dict(art=art,empfaenger=x["empfaenger"],ort=x["projektort"],land=x["projektland"],
                     soll=geld(x["geprueft_faelliger_gesamtbetrag"]),objekt=x["anlageobjekt"])
        bestehend=s["forderungen"].setdefault(fid,dict(claim,bezahlt=0))
        if any(bestehend[key]!=v for key,v in claim.items()):
            raise ValueError("Widersprüchliche Rechnung oder Zeichnung unter gleichem Anspruch.")
        outside = ort!=x["projektort"]
        betrag=min(geld(x["freiwillig_genehmigt"]),claim["soll"]-bestehend["bezahlt"],frei,
                   s["basis"]-s["ausgegeben"])
        if outside:
            betrag=min(betrag,s["basis"]//3-s["aussen"])
        if x["eignung_geprueft"] is not True:
            betrag = 0
        aktie=0
        if art=="kapitalzeichnung":
            # Nur neu ausgegebene Anteile. Keine Güterlieferung und keine Sekundärmarkttransaktion.
            info=x["emission"]
            preis=geld(info["preis_je_anteil"])
            if preis==0:raise ValueError("Ein positiver Zeichnungspreis ist erforderlich")
            eig=info["eig02"]
            if eig not in ("geprueft","offen"):
                raise ValueError("Für echte Eigentumsemission ist ein geprüfter EIG-Status erforderlich.")
            issuer = claim["objekt"]
            reg = s["anteilsregister"].get(issuer)
            if reg is None:
                reg=dict(gesamt=geld(info["bestand_gesamt"]),auswaertig=geld(info["bestand_auswaertig"]),
                         fonds_teile=0,gebiet=info["emittentengebiet"])
                if reg["auswaertig"]>reg["gesamt"]:raise ValueError("Ungültiger Anteilsbestand")
                s["anteilsregister"][issuer]=reg
            if reg["gebiet"]!=info["emittentengebiet"] or not reg["gebiet"] or not daten["eig_herkunftsgebiet"]:
                raise ValueError("Eindeutige Gebietskennungen der EIG-Prüfung erforderlich")
            aktie=betrag//preis if eig!="offen" else 0
            foreign=outside or daten["eig_herkunftsgebiet"]!=reg["gebiet"]
            if eig=="geprueft" and foreign:
                # Auswärtiger Anteil nach der Zeichnung höchstens 33/100 im geprüften Kern.
                aktie=min(aktie,max(0,(33*reg["gesamt"]-100*reg["auswaertig"])//67))
            betrag=aktie*preis
            reg["gesamt"]+=aktie
            reg["auswaertig"]+=aktie*foreign
            reg["fonds_teile"]+=aktie
        elif x.get("istlieferung_bestaetigt") is not True:
            betrag=0
        s["kasse"]-=betrag
        s["ausgegeben"]+=betrag
        s["aussen"]+=betrag*outside
        bestehend["bezahlt"]+=betrag
        frei-=betrag
        emp=claim["empfaenger"]
        s["konten"][emp]=s["konten"].get(emp,0)+betrag
        anlage=art+"/"+claim["objekt"]
        s["aktiva"][anlage]=s["aktiva"].get(anlage,0)+betrag
        journal.append(dict(zahlbeleg=zahl,forderung=fid,zahlungsgrund=art,zahlung=betrag,neue_anteile=aktie,
                            sachlieferung_abgerechnet=betrag if art=="lieferrechnung" else 0))
    assert s["aussen"]<=s["basis"]//3 and s["ausgegeben"]<=s["basis"]
    assert s["ausgegeben"]==sum(s["konten"].values())==sum(s["aktiva"].values())
    return {"schlussvortrag":s,"zahlungsjournal":journal}


def tests():
    example=json.loads((Path(__file__).parent/"zeichnung.json").read_text(encoding="utf8"))
    r=fortschreiben(example)
    s=r["schlussvortrag"];j=r["zahlungsjournal"][0]
    assert j["neue_anteile"]==15 and j["zahlung"]==30 and not j["sachlieferung_abgerechnet"]
    assert s["aussen"]==30 and s["anteilsregister"]["Werk"]["fonds_teile"]==15
    d=copy.deepcopy(example);del d["kasse_anfang"]
    try:fortschreiben(d,s)
    except ValueError:pass
    else:raise AssertionError("Doppelbeleg akzeptiert")
    d["auftraege"][0]["zahlbeleg"]="Z2"
    assert fortschreiben(d,s)["zahlungsjournal"][0]["zahlung"]==0  # dieselbe Tranche vollständig außen genutzt
    x=copy.deepcopy(example);x["auftraege"][0]["emission"]["emittentengebiet"]="fremdes Gebiet"
    x["auftraege"][0]["emission"]["bestand_auswaertig"]=30
    j=fortschreiben(x)["zahlungsjournal"][0]
    assert j["neue_anteile"]==4 and j["zahlung"]==8
    x["auftraege"][0]["emission"]["eig02"]="offen"
    assert fortschreiben(x)["zahlungsjournal"][0]["zahlung"]==0
    x=copy.deepcopy(example);q=x["auftraege"][0];q.update(zahlungsgrund="lieferrechnung",istlieferung_bestaetigt=True,geprueft_faelliger_gesamtbetrag=12)
    r=fortschreiben(x);assert r["zahlungsjournal"][0]["sachlieferung_abgerechnet"]==12
    del x["kasse_anfang"];q["zahlbeleg"]="Z3"
    assert fortschreiben(x,r["schlussvortrag"])["zahlungsjournal"][0]["zahlung"]==0 # dieselbe Rechnung mit anderer Zahlungs-ID
    return 7


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("eingabe",nargs="?",type=Path)
    p.add_argument("--vortrag",type=Path,help="Vollständige JSON-Ausgabe der vorigen Abrechnung")
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:print(tests(),"Fortschreibungs- und Zeichnungsproben bestanden.")
    else:
        if a.eingabe is None:p.error("Eingabe fehlt")
        last=json.loads(a.vortrag.read_text(encoding="utf8"))["schlussvortrag"] if a.vortrag else None
        print(json.dumps(fortschreiben(json.loads(a.eingabe.read_text(encoding="utf8")),last),indent=2,ensure_ascii=False))
