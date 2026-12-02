"""Prüft das entpackte Paket: Prüfsummen aller Dateien, Abdeckung der Jahre und Länder, Regelangaben.

Aufruf im entpackten Ordner:  python -B pruefen.py
Braucht nur die Standardbibliothek von Python 3.10 oder neuer.
"""
import csv
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent


def main():
    nachweis = json.loads((HIER / "nachweis.json").read_bytes())
    fehler = []
    for name, soll in nachweis["mitglieder_sha256"].items():
        pfad = HIER / name
        if not pfad.is_file():
            fehler.append("fehlt: " + name)
        elif hashlib.sha256(pfad.read_bytes()).hexdigest() != soll:
            fehler.append("Prüfsumme weicht ab: " + name)
    regel = nachweis["regel"]
    if not (regel["nenner"] == 500 and float(regel["schwelle"]) == 0.002 and regel["sperre_einschliesslich"] is True):
        fehler.append("Regelangaben")
    welt = list(csv.DictReader(io.StringIO((HIER / "welt.csv").read_text(encoding="utf-8-sig"), newline="")))
    if len(welt) != nachweis["weltjahre"] or regel["messspalte"] not in welt[0]:
        fehler.append("Welttabelle")
    zeilen = 0
    for lauf in nachweis["primaerlaeufe"] + nachweis["referenzen"]:
        roh = gzip.decompress((HIER / "laender" / (lauf + ".csv.gz")).read_bytes()).decode("utf8")
        tabelle = list(csv.DictReader(io.StringIO(roh, newline="")))
        jahre = {r["jahr"] for r in tabelle}
        for jahr in jahre:
            if len({r["land"] for r in tabelle if r["jahr"] == jahr}) != 193:
                fehler.append("Länderzahl %s %s" % (lauf, jahr))
                break
        zeilen += len(tabelle)
    if zeilen != nachweis["laenderjahre"]:
        fehler.append("Länderjahre %d statt %d" % (zeilen, nachweis["laenderjahre"]))
    if fehler:
        print("\n".join(fehler))
        sys.exit(1)
    print("Paket in Ordnung: %d Dateien, %d Weltjahre, %d Länderjahre." % (len(nachweis["mitglieder_sha256"]), len(welt), zeilen))


if __name__ == "__main__":
    main()
