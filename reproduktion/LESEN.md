# Daten und Nachrechnung

Dieses Paket enthält sechs Modellreihen für 193 Länder. Die Rückschau umfasst 2006 bis 2024, die Zukunft 2027 bis 2100.
In jedem Zeitraum gibt es einen Lauf ohne Reform, einen PM-Grundlauf und einen PM-Lauf, der zusätzlich die Hälfte der
im Modell noch erreichbaren verdeckten Lohn- und Gewinnbasis erfasst. Das sind Modellrechnungen, keine Vorhersagen.

## Daten lesen

* `welt.csv` enthält 279 Weltjahre. Die sechs Dateien in `laender/` enthalten zusammen 53.847 Länderjahre.
  In `felder.json` stehen Bedeutung und Einheit jeder Spalte. Ein leeres Feld heißt: nicht bestimmt oder für diesen Lauf nicht anwendbar.
* Für die Indizes der 193 Länder ist der Nenner die Produktion des Laufs ohne Reform im Startjahr des Zeitraums.
  In `vergleich185.csv` steht daneben ein Abgleich mit beobachteten Werten für 185 Länder von 2006 bis 2024,
  gerechnet mit den Gewichten aus `gewichte185.csv`.
* Die Regel S-08 gilt in dieser Fassung so: Fehlt in einem Land mindestens einem von 500 Menschen das Geld für
  ausreichende Ernährung, entfallen dort die Zuschläge auf Güter und Boden, und neue freiwillige Vorhaben warten.
  Maßgeblich ist das letzte abgeschlossene Jahr. Die Spalte dazu heißt `unter_kalibrierter_kaufkraftgrenze_zielhilfe_mio`.
  Die Spalten zur örtlichen Linie aus Warenkorb und Wohnkosten sind ein Vergleichswert und steuern nichts.
* Der Staatshaushalt erhält zuerst die allgemeine Hilfe des Bürgertopfs. Je 100 WE regulärer Bemessungsgrundlage werden
  außerdem immer 3 WE erhoben: zuerst für Renten und Staat, soweit ihnen danach noch Geld fehlt, der Rest an die Städte.
  Aus der Abgabe von 75 WE bleiben damit 72 WE für die weitere Verteilung.
* Stufe 2 (1. Dezember 2026): Der Staat trägt alle Löhne im öffentlichen Dienst, bezahlt in Lohnblöcken je Bereich.
  Die Städte tragen 55 % der öffentlichen Investitionen (Gebäude und städtische Infrastruktur). Sie erheben Gebühren
  für Müll, Wasser, Abwasser und Nahverkehr (1,2 % der Wirtschaftsleistung; die zwei untersten Einkommensgruppen zahlen
  nicht). Was sie aus den drei Punkten nach ihrem Investitionsanteil übrig haben, vergeben sie als Bauaufträge für
  Wohnungen; die Mieten (4 % des Bestands) fließen an die Stadt. Die Regeln stehen in `instrument/stufe2.py`.
* Stufe 3 (1. Dezember 2026): Die Städte legen die Hälfte dessen, was ihre Kasse im Jahr dazugewinnt, als Eigenkapital in Betriebe an
  (55 % Industrie, Energie und Bau, also Stadtwerke; 30 % Dienstleistungen; 15 % Landwirtschaft und Nahrung). Bis zu einem Drittel geht
  über die Städtepartnerschaften an Partnerstädte in anderen Ländern. Sie erhalten ihren Anteil an den Ausschüttungen. Neue Anteile
  nur, wo niemand hungert und keine Waren knapp sind. Die Regeln stehen in `instrument/stufe3.py`.
* `stadtfonds/`, `vollzug/` und `nebenrechnungen.md` enthalten zwei getrennte Beispielrechnungen (Anlage kommunaler Überschüsse,
  Kosten im Strafvollzug). Sie gehen nicht in die sechs Reihen ein.

## Paket prüfen

Python 3.10 oder neuer genügt. Im entpackten Ordner prüft der folgende Aufruf die Prüfsummen aller Dateien,
die Abdeckung der Jahre und Länder und die Angaben zur Regel:

```text
python -B pruefen.py
```

## Die Reihen neu berechnen

Dafür wird zusätzlich NumPy gebraucht und der Rechenkern 1.9.7 mit seinen Eingaben. Beide Archive in denselben leeren Ordner entpacken:

| Archiv | SHA-256 |
| --- | --- |
| [Rechenkern und Eingaben](https://pm-world.pages.dev/world/archiv/stand-vor-gesamtupdate/world/wirtschaft/pruefung197/PM_World_1-9-7_reproduzierbar.zip) | `92c20fd3e69e1718474276ada60eec72eb5f848f6baf92e71acf8f0e69557657` |
| [Referenzläufe und Ausgangsdaten](https://pm-world.pages.dev/world/archiv/stand-vor-gesamtupdate/world/wirtschaft/pruefung197/PM_World_1-9-7_Referenzlaeufe.zip) | `383822bc79450580345090a08da96de5c818d2e079b7193ca1d019ec5f6d687f` |

Danach aus dem Ordner `instrument` dieses Pakets:

```text
python -B -X utf8 prueflauf.py --paket PFAD/PM_World_1-9-7 --je 500 H_PLUS_UMBAU_NAHRUNG_Q500_REGEL H_PLUS_UMBAU_NAHRUNG_Q500_REGEL50
python -B -X utf8 prueflauf.py --paket PFAD/PM_World_1-9-7 --je 500 PLUS_UMBAU_NAHRUNG_Q500_REGEL PLUS_UMBAU_NAHRUNG_Q500_REGEL50
```

Die Läufe schreiben ihre Archive in den Ordner `instrument`. Ein Lauf bis 2100 braucht rund fünf Minuten.
Aus den vier Archiven und den beiden Läufen ohne Reform erzeugt dann dieser Aufruf die Tabellen:

```text
python -B -X utf8 aktuelle_daten.py --basis PFAD/PM_World_1-9-7 --laeufe instrument --ausgabe neu
```

Die Methode steht in `instrument/Methode.md`. Welche Prüfungen gelaufen sind und wo die Grenzen liegen, steht in `nachweis.json` unter `pruefung`.

## Was diese Zahlen nicht sagen

Die Zahl der Menschen ohne ausreichende Ernährung ist eine Schätzung der Kaufkraft in sieben Einkommensgruppen je Land.
Sie beobachtet keine Mahlzeiten. Die zusätzliche Erfassung verdeckter Einkommen ist eine Annahme;
welche Wirkung ein Verzicht auf Bargeld in der Wirklichkeit hätte, lässt sich aus diesen Läufen nicht ablesen.
