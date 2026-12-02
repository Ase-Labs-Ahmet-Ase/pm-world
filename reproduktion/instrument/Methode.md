# Methode: Schwelle „ausreichende Ernährung“, eine Person je 500

Stand 1. Dezember 2026 (Stufen 2 und 3 der Rechenkern-Korrektur; Regel zur Ernährungsschwelle unverändert seit 29. November 2026).

## Stufe 2: Aufgaben, Löhne, Gebühren und die drei Punkte

Seit dem 1. Dezember 2026 rechnen alle Läufe mit diesen Regeln (`stufe2.py`, Einstellung `stufe2` in `prueflauf.py`):

- **Betrieb und Gebäude:** Der Staat trägt unter PM alle Löhne des öffentlichen Dienstes (vorher drei Viertel).
  Die Stadt trägt 55 % der öffentlichen Investitionen, also Gebäude und städtische Infrastruktur. Sie zahlt sie aus dem,
  was nach ihren laufenden Aufgaben übrig ist; was nicht geliefert wird, geht an sie zurück.
- **Lohnblöcke:** Der Lohnspiegel gilt je Bereich (Schule, Gesundheit, Verwaltung, Polizei, Bauhof, Gerichte,
  Parlament und Regierung), bezogen auf die unterste Lohnstufe des eigenen Blocks.
- **Gebühren der Stadt:** Für Müll, Wasser, Abwasser und Nahverkehr erhebt die Stadt kostendeckende Gebühren
  (1,2 % der Wirtschaftsleistung, mit der Reformphase). Die zwei untersten Einkommensgruppen zahlen nicht; solange im
  Land gehungert wird (Schwelle oben), ruhen die Gebühren. Hat die Stadt keine offene Aufgabe, geht die Hälfte ihres
  Überschusses aus Gebühren und Mieten in den Bürgertopf.
- **Drei Punkte:** Je 100 WE regulärer Bemessungsgrundlage werden immer 3 WE erhoben. Renten und Staat erhalten wie
  bisher, was ihnen nach der allgemeinen Hilfe fehlt (höchstens 3 WE, geteilt nach Höhe der Lücken). Den Rest bekommt
  die Stadt. Sie zahlt damit zuerst ihren Investitionsanteil und vergibt dann Bauaufträge für Wohnungen, bis ihr
  Bestand 45 % der Wirtschaftsleistung erreicht; danach geht nicht Verbautes an den Bürgertopf zurück.
  Wohnungen zählen nicht als Infrastruktur, die die Produktivität hebt (Abnutzung 2 % im Jahr).
- **Mieten:** 4 % des Wohnungsbestands im Jahr. Die Mieter zahlen an die Stadt statt an private Vermieter; im Modell
  kommt das Geld deshalb aus der Kasse der Dienstleister, höchstens 30 % davon.
- Kontrolllauf ohne Stufe 2 (Kennung `_OHNEST2_`): gibt den Stand vor Stufe 2 exakt wieder (444 Felder, keine Abweichung).

## Stufe 3: städtische Betriebe, Energie und gemeinsame Beteiligungen der Städte

Seit dem 1. Dezember 2026 (abends) rechnen alle Läufe zusätzlich mit `stufe3.py` (Einstellung `stufe3`):

- **Freies Geld:** die Hälfte dessen, was die Kasse der Städte seit der Anlage im Vorjahr dazugewinnt, höchstens bis zu einer
  Rücklage von einem halben Jahr laufender Aufgaben. Der angesammelte Bestand bleibt für Sozial- und Gesundheitsleistungen.
- **Städtische Betriebe:** Das Geld geht als Eigenkapital in Betriebe: 55 % Industrie, Energie und Bau (Stadtwerke; Energie ist im
  Rechenkern Teil dieser Branche), 30 % Dienstleistungen, 15 % Landwirtschaft und Nahrung. Die Betriebe kaufen damit über ihre
  gewöhnliche Anlagenbestellung neue Anlagen; nicht Geliefertes geht an die Stadt zurück.
- **Gemeinsame Beteiligungen („Kettenhemd“):** Bis zu einem Drittel geht an Partnerstädte in anderen Ländern, verteilt nach den
  Städtepartnerschaften des Rechenkerns (Projekte `ST_*`). Die Ströme laufen wie die privaten Beteiligungen nach EIG-02 über das
  Verrechnungskonto und die Geldprüfung je Land.
- **Ertrag:** Das gebaute Kapital gehört anteilig der Stadt; sie erhält ihren Anteil an den Ausschüttungen der Betriebe. Ohne offene
  Aufgabe geht die Hälfte ihres Überschusses aus Gebühren, Mieten und Ausschüttungen in den Bürgertopf.
- **Grenzen:** alle Städte zusammen höchstens ein Drittel des Kapitals einer Branche je Land; je Jahr höchstens 10 % der gewöhnlichen
  Anlagenbestellung; keine neuen Anteile, wo die Schwelle oben erreicht ist oder im Vorjahr Nahrung oder Industrie und Bau knapp waren.
- Kontrolllauf ohne Stufe 3 (Kennung `_OHNEST3_`): gibt den Stand von Stufe 2 exakt wieder (466 Felder, keine Abweichung).

## Die Regel

Ein Land gilt als Land mit Hunger, wenn im letzten abgeschlossenen Jahr mindestens einer von 500 Menschen
(Anteil ab einschließlich 0,002) das Geld für ausreichende Ernährung fehlt. Dann entfallen dort die beiden
Zuschläge auf Güter und auf Boden, und neue freiwillige Vorhaben warten (zivile Industrieumstellung,
gemeinsame örtliche Investitionen). Unter der Schwelle gilt der zulässige Zuschlag in voller Höhe.
Die reguläre Hilfe für Menschen läuft in beiden Fällen weiter.

## Die Messung

Je Land und Jahr wird geschätzt, wie viele Menschen nach gezielter Hilfe unter der Ernährungsgrenze des Landes liegen.

- Die Ernährungsgrenze je Land steht in `daten/grundbedarf_land.json` des Rechenkerns (`rueck.mu` für die Rückschau,
  `voraus.mu` für die Zukunft, Grenze = exp(mu)). Sie ist an Ernährungsdaten geeicht.
- Gerechnet wird in sieben Einkommensgruppen je Land mit einer Streuung je Land (`sigma_land`).
- Die gezielte Hilfe wird an der örtlichen Sicherungslinie bemessen; wer erreicht wird, zählt nicht mehr.
- Die Funktion `ernaehrungsquote` in `messung_s08.py` rechnet dasselbe wie die Auswertung des Rechenkerns
  (`skripte/je_person.py`, `messen(grenze="hunger", vorsichtig=False, reichweite=1)`).
- Die frühere Messung an der Linie aus Warenkorb und Wohnkosten läuft als `s08_quote_breit` mit. Sie steuert nichts.

## Annahmen

- Im ersten Jahr gibt es keine Vorjahresmessung. Der Hauptlauf sperrt dann vorsorglich.
  Zwei Kontrollläufe (`…_STARTFREI_REGEL`) geben das erste Jahr frei und zeigen, wie viel an dieser Annahme hängt.
- Die Läufe `…_REGEL50` erfassen zusätzlich die Hälfte der im Modell noch erreichbaren verdeckten Lohn- und Gewinnbasis.
  Das ist eine Rechenannahme. Die Wirkung eines Verzichts auf Bargeld ist damit nicht bestimmt.
- Grundlage ist das Paket 1.9.7 mit Eigentumsregel, kontinentaler Ebene (Versuchsquote 10 %), Städtenetz,
  ziviler Umstellung und Aufbauangebot, dazu die Drei-Punkte-Regel und der Ausschluss des Militärs ab Beitritt.

## Was geprüft ist

- Alle 50 Kassenprüfungen liegen in allen sechs Läufen unter 1e-6.
- Die Quote im Lauf stimmt je Land und Jahr mit der Auswertung überein (größte Abweichung 0).
- In jedem Länderjahr ist genau dann gesperrt, wenn die Ernährungsquote des Vorjahrs mindestens 0,002 beträgt.
  In keinem gesperrten Länderjahr wird ein Zuschlag erhoben oder ein freiwilliges Vorhaben neu bestellt.
- Ein zweiter vollständiger Rechengang ergab dieselben Werte.
- Eine zweite, unabhängige Prüfung von Programmtext und Läufen fand keinen Rechenfehler.

## Grenzen

- Das Städtenetz und ein Zuschlag im Handelsausgleich folgen im Rechenkern weiter dem früheren Hungermaß am Geld.
  Beide steuern die Sperre nicht.
- Im zweiten Jahr sind viele Länder gesperrt (rund 123 im Jahr 2028), weil die Messung des ersten Jahres
  noch den Zustand vor der Hilfe zeigt. Im dritten Jahr sind es 8.
- Die Messung schätzt Kaufkraft. Sie beobachtet keine Mahlzeiten und keine einzelnen Personen.
- Weil die Sperre am Vorjahr hängt, wechseln manche Länder Jahr für Jahr zwischen gesperrt und frei
  (mit Stufe 2 in 34 Ländern mindestens achtmal zwischen 2028 und 2057, vorher 27). Mittelwerte über mehrere Jahre
  glätten diesen Wechsel; einzelne Jahre schwanken dort stärker.
- Das Modell kennt keine einzelnen Städte und keinen eigenen Wohnungsmarkt. Städtische Betriebe, Energieversorgung
  und gemeinsame Investitionen mehrerer Städte sind in Stufe 2 noch nicht gerechnet.

## Nachrechnen

Aus dem Ordner `instrument`, mit dem entpackten Paket 1.9.7 daneben:

```text
python -B -X utf8 prueflauf.py --paket PFAD_ZUM_PAKET_1-9-7 --je 500 H_PLUS_UMBAU_NAHRUNG_Q500_REGEL
python -B -X utf8 prueflauf.py --paket PFAD_ZUM_PAKET_1-9-7 --je 500 PLUS_UMBAU_NAHRUNG_Q500_REGEL
```

Dieselben Aufrufe mit `…_REGEL50` und `…_STARTFREI_REGEL` erzeugen die übrigen Läufe. Ein Lauf bis 2100 braucht rund fünf Minuten.
