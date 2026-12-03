# Methode: Schwelle „ausreichende Ernährung“, eine Person je 500

Stand 3. Dezember 2026 · Fassung 1.9.8-korrektur. Technische Korrekturen und der ausdrücklich freigegebene gestufte Wiederanlauf der zusätzlichen Dienstefinanzierung sind eingearbeitet.

## Korrekturen und Regelentscheid vom 3. Dezember 2026

- Kommunales Eigenkapital ist im Terminmarkt ausschließlich für Anlagen reserviert. Nicht gelieferte Anteile gehen an die Stadt zurück. Bezahlung und erworbenes Eigentum verwenden dieselbe Grundlage; die Betriebskasse darf das reservierte Geld nicht für Inputs verbrauchen.
- Die allgemeine Staatshilfe B-04 wird vor der gesamten Drei-Punkte-Entnahme bemessen, einschließlich des Stadtanteils. Verfügbare Mittel und tatsächlicher Bedarf begrenzen die Zahlung weiterhin.
- Drei-Punkte-Zweckmittel bezahlen zuerst den städtischen Investitionsanteil; nur ihr danach verbleibender Teil finanziert Wohnungen. Rückgaben für nicht gelieferte Infrastruktur gehen in den Zweckvorrat zurück.
- Städtische Beteiligungen erhalten bei gleichem Kapitalanspruch ihren Anteil an der Bruttodividende. Der vorherige private Auslandsabzug mindert diesen Anspruch nicht nochmals.
- **Neue, vom Urheber bestätigte S-08-Diensteregel:** Nach einer Freigabe kehrt nur die zusätzliche Finanzierung öffentlicher Dienste aus dem Bürgertopf in Schritten von 25 Prozentpunkten je Jahr zurück: 0,25; 0,50; 0,75; 1,00. Bei erneuter Sperre fällt sie sofort auf null. Die normale Menschenhilfe läuft weiter. Dies ist keine Begrenzung der Bürgerauszahlung um 25 Prozent.
- Die binäre Schutzsperre für Waren-/Bodenzuschläge und neue freiwillige Vorhaben bleibt unverändert: bei Vorjahresquote ab einschließlich 0,002 gesperrt. Die graduelle Rückkehr betrifft ausschließlich die zusätzliche Dienstefinanzierung.
- Der alternative bisherige Dienstepfad bleibt über `prueflauf.py --s08-modus basis` nachrechenbar. Der neue Hauptpfad verwendet `--s08-modus wiederanlauf` als Standard.

Die Variantenvergleiche zeigen Vorteile und Kosten; auch die neue Regel beseitigt langfristige Auszahlungsschwankungen nicht vollständig. Produktion, reale Käufe, offene öffentliche Aufgaben und Ernährungslücke sind gemeinsam zu beurteilen.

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
- Die frühere Kontrollprüfung ohne Stufe 2 ist in der archivierten Fassung 1.9.7 dokumentiert. Aktuelle Fehler- und Mittelzuordnungsprüfungen stehen im Nachweis dieser Ausgabe.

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
- Ohne Stufe-3-Finanzierung delegiert der neue Marktpfad an die ursprüngliche Funktion. Ein eigener Regressionstest prüft diese Gleichheit.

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

- Die neu berechneten Haupt- und Kontrollläufe bestehen die Kassen-, Länder-, Finanzierungs-, Eigentums- und Zweckmittelprüfungen; tatsächliche Anzahlen und größte Reste stehen in `nachweis.json`.
- Die Vektormessung und eine elementweise skalare Gegenrechnung werden über alle veröffentlichten PM-Länderjahre abgeglichen; Rundungstoleranz und Ergebnis stehen im aktuellen Nachweis.
- In jedem Länderjahr ist genau dann gesperrt, wenn die Ernährungsquote des Vorjahrs mindestens 0,002 beträgt.
  In keinem gesperrten Länderjahr wird ein Zuschlag erhoben oder ein freiwilliges Vorhaben neu bestellt.
- Haupt- und Startkontrollreihen wurden vollständig neu berechnet. Der integrierte Wiederanlauf wird zusätzlich mit den vorher getrennt gerechneten Kandidatenpfaden verglichen.
- Kleine unabhängige Gegenfälle prüfen ausdrücklich Nichtlieferung, Teillieferung, zwei Finanzierungsquellen, Zweckbindung, vollständige drei Punkte und Dividendenansprüche. Das ist keine Garantie empirischer Gültigkeit oder vollständiger Fehlerfreiheit.

## Grenzen

- Das Städtenetz und ein Zuschlag im Handelsausgleich folgen im Rechenkern weiter dem früheren Hungermaß am Geld.
  Beide steuern die Sperre nicht.
- Im zweiten Jahr sind viele Länder gesperrt (rund 123 im Jahr 2028), weil die Messung des ersten Jahres
  noch den Zustand vor der Hilfe zeigt. Im dritten Jahr sind es 8.
- Die Messung schätzt Kaufkraft. Sie beobachtet keine Mahlzeiten und keine einzelnen Personen.
- Weil die Sperre am Vorjahr hängt, wechseln manche Länder Jahr für Jahr zwischen gesperrt und frei
  und die Auszahlungen schwanken. Der freigegebene Wiederanlauf dämpft diese Rückkopplung, beseitigt sie aber nicht vollständig. Die öffentlichen Variantenvergleiche nennen Zeitraum, Definition und Nebenwirkungen. Mehrjahresmittel in einer Grafik ändern den Mechanismus nicht.
- Das Modell kennt keine einzelnen Städte und keinen eigenen Wohnungsmarkt. Städtische Betriebe und gemeinsame Investitionen werden in Stufe 3 aggregiert abgebildet; Energie ist Teil von Industrie, Energie und Bau und kein eigener Strommarkt.

## Nachrechnen

Aus dem Ordner `instrument`, mit dem entpackten Paket 1.9.7 daneben:

```text
python -B -X utf8 prueflauf.py --paket PFAD_ZUM_PAKET_1-9-7 --je 500 H_PLUS_UMBAU_NAHRUNG_Q500_REGEL
python -B -X utf8 prueflauf.py --paket PFAD_ZUM_PAKET_1-9-7 --je 500 PLUS_UMBAU_NAHRUNG_Q500_REGEL
```

Dieselben Aufrufe mit `…_REGEL50` und `…_STARTFREI_REGEL` erzeugen die übrigen Läufe. Ein Lauf bis 2100 braucht rund fünf Minuten.
