"""Prüft die räumliche Auflösung am Original und an allen vier B2-Jahresarchiven."""
import argparse
import ast
import csv
import gzip
import hashlib
import json
from pathlib import Path
from fonds_anschluss import abrechnen

HERE=Path(__file__).resolve().parent
NAMES=("H_PLUS_UMBAU_REGEL","H_PLUS_UMBAU_REGEL50","PLUS_UMBAU_REGEL","PLUS_UMBAU_REGEL50")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket",type=Path,required=True)
    parser.add_argument("--daten",type=Path,default=HERE.parent)
    args=parser.parse_args()
    m=args.paket/"Rechnung/Kern_1-9-6_2026-11-24/kern/Modell"
    tree=ast.parse((m/"konfiguration.py").read_text(encoding="utf8"))
    proj=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PROJEKTE" for t in n.targets))
    known=[{kw.arg:ast.literal_eval(kw.value) for kw in d.keywords} for d in proj.elts]
    inland=next(p for p in known if p["id"]=="DE_Inland")
    assert inland["sponsor"]==inland["receiver"]=="DEU" and "Schweinfurt" in inland["name"]
    report=dict(bezugsprojekte=known,sha_konfiguration=sha(m/"konfiguration.py"),sha_modell=sha(m/"modell.py"),
                pruefumfang="Replay des unbesetzten Datenanschlusses auf geschlossenen Länderjournalen; keine dynamische neue Weltrechnung.",
                empirischer_effekt_auf_reale_produktion=None,gemessene_stadtfonds=0,reihen=[])
    for name in NAMES:
        path=args.daten/(name+"_laender.csv.gz")
        count=0
        with gzip.open(path,"rt",encoding="utf8",newline="") as f:
            rd=csv.DictReader(f)
            assert "land" in rd.fieldnames and "stadt" not in rd.fieldnames
            for row in rd:
                r=abrechnen(dict(periode=row["jahr"],waehrungsuntereinheit="Mrd WE",fonds=[],projekte=[],
                                 empfaengerkonten={},freiwillige_auftraege=[]))
                assert r["geldgeber_an_empfaenger"]==0 and not r["journal"]
                count+=1
        assert count == 193*(19 if name.startswith("H") else 74)
        report["reihen"].append(dict(lauf=name,laenderjahre=count,unveraendertes_eingangsjournal_sha256=sha(path),
                                      buchbare_zusaetzliche_anlagen_aus_belegten_stadtdaten=0))
    target=HERE/"Abdeckungspruefung.json"
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print(sum(i["laenderjahre"] for i in report["reihen"]),inland["name"])
if __name__=="__main__":
    main()
