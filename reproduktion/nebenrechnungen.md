# Stadtfonds und Haftkosten

Die beiden Nebenrechnungen verwenden ausgewiesene Beispielkonten. Die Welt- und Länderreihen enthalten für diese beiden Regeln keinen zusätzlich unterstellten Ertrag und keine zusätzlich unterstellte Einsparung.

## N-06 · Kommunale Anlage

Das Programm zieht am Stichtag fällige Verpflichtungen und die Pflichtreserve ab. Die Stadt kann den Überschuss behalten oder in geeignete örtliche Vorhaben investieren. Für Anlagen außerhalb des eigenen Orts beträgt die Obergrenze ein Drittel dieses Überschusses. Auch eine zweite Stadt desselben Lands gilt als auswärtig. Bei einer Eigenkapitalzeichnung prüft das Programm außerdem den schon bestehenden auswärtigen Eigentumsanteil des Projekts. Eine Zahlung für neue Anteile erzeugt im Modell keine zusätzlichen gelieferten Waren. Belege und Kontostände werden über den Periodenwechsel fortgeführt.

Die Zahlen des Weltmodells enthalten die kommunale Reserve je Land. Ein vollständiges Stichtagsinventar der einzelnen Städte mit der örtlichen Bindung, fälligen Verpflichtungen, nachweislich geeigneten Vorhaben und Eigentümern fehlt. Eine weitere BIP-Kurve für diese Anlageregel lässt sich damit nicht belegen. Die frühere Bestandsprüfung im Unterordner `stadtfonds/` deckt vier ausdrücklich bezeichnete Forschungsreihen ab. Der aktuelle Datenabgleich ist gesondert im Paketnachweis ausgewiesen.

```text
python -B stadtfonds/fonds_anschluss.py --test
python -B stadtfonds/fortschreiben.py --test
python -B stadtfonds/fortschreiben.py stadtfonds/zeichnung.json
```

## S-02 · Lohnschutz und Einrichtungskosten

Die aktuelle Regel schützt einen angemessenen Teil des persönlichen Lohns. Die Höhe wird noch fachlich bestimmt. Der Beispieldatensatz nimmt 5 WE geschützten Lohn an. Die Arbeitnehmerin bzw. der Arbeitnehmer erhält bei 100 WE Bruttolohn und 75 WE regulärem Beitrag 25 WE persönlichen Lohn. Dazu kommen im Beispiel 12 WE persönliche Bürgerauszahlung. Bei 40 WE Kosten kann die Anstalt 20 WE aus dem verfügbaren Lohn und 12 WE aus der Bürgerauszahlung erhalten. Der Person bleiben 5 WE. Die Anstalt trägt 8 WE, es entsteht keine persönliche Schuld. Bei 10 WE Kosten zahlt die Person 10 WE aus dem Lohn und behält 15 WE Lohn und 12 WE Bürgerauszahlung.

Zusammen fließen 42 WE an die Beispielanstalt. Ihre Werkstatt erhält im separaten Betriebsbeispiel 180 WE Erlöse von außen und 30 WE aus einem öffentlichen Auftrag. Für Werkstatt und weiteren Betrieb entstehen 220 und 100 WE Kosten. Von 320 WE Ausgaben decken die genannten Einnahmen 252 WE. Es bleiben 68 WE vor Zuschuss. Beim Zusammenfassen mehrerer öffentlicher Haushalte ist den 30 WE Auftragserlös eine Ausgabe der kaufenden Behörde zuzuordnen.

Die Programme rechnen je Einzelperson und anschließend in den Institutionskonten. In den Weltlauf werden keine vergleichbaren Einzelkonten mit Lohnschutz und Haftkosten eingespeist.

```text
python -B vollzug/pruefen_vollzug.py
python -B vollzug/vollzug.py vollzug/vollzug_beispiel.json
```

## Z-05 · Illustrativer Entzug neuer Bankkredite

`kreditprobe.csv` vergleicht den freigegebenen Hauptlauf mit demselben Lauf ohne neue Bankkredite ab Reformbeginn. Die Probe benutzt nur den bereits vorhandenen Schalter `bank_neu_gesperrt`. Sie führt keine Ersatzfinanzierung ein und berechnet deshalb nicht die Wirkung einer finanzierten neuen Bankordnung. Im Jahr 2024 ändern sich die reale Erzeugung um −0,026 % und die Käufe je Person um −1,10 %; im Jahr 2100 um −0,419 % bzw. −0,353 %. Ernährungs- und Aufgabenwerte stehen je Jahr und mit unveränderten Einheiten in der Tabelle. `kreditprobe.json` nennt Quellen, Prüfsummen und Grenzen.

```text
python -B proben/kreditprobe.py --paket ENT_PACKTER_KERN --ausgabe AUSGABE
python -B proben/kreditprobe.py --paket ENT_PACKTER_KERN --ausgabe AUSGABE --historisch
```
