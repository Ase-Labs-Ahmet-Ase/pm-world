# N6 · Was Städte freiwillig anlegen können

Erst wenn fällige Verpflichtungen und Pflichtreserve gedeckt sind, gibt es einen investierbaren Überschuss. Eine Stadt darf den gesamten Überschuss behalten oder für geeignete Vorhaben am eigenen Ort verwenden. Auswärts darf sie insgesamt höchstens ein Drittel des Überschusses anlegen. Eine zweite Stadt desselben Landes zählt als auswärts. Die Berechnung bezieht sich auf einen Fonds an einem Stichtag. Sie verlangt keine ausländische Beteiligung.

## Welche Daten tatsächlich vorliegen

Im veröffentlichten Kern enthält das Landeskonto `mr` die aggregierte kommunale Reserve jeder der 193 Volkswirtschaften. Finanzierung, Entnahme und Abschlusssaldo werden je Land geführt (`modell.py:259,686,2446,3236,3505`). Die vier Standardprojekte in `konfiguration.py:117–130` haben einen geplanten Jahresbetrag und zwei Länder für die Kostenbeteiligung. Das Inlandsvorhaben Würzburg–Schweinfurt ist darin namentlich belegt: Start 2030, neun Jahre, geplanter Jahresbetrag 0,073 in der internen Modelleingabe und Kostenbeteiligung 50:50. In der volkswirtschaftlichen Abrechnung ordnet `modell.py:77–78` beide Beteiligten demselben Deutschlandkonto zu. Bei diesem Projekt fehlt damit eine geschlossene Rechnung für die jeweilige Stadtkasse und ihre Pflichtreserve. Die anderen drei Standardprojekte verbinden Länder, geben aber keine Stadtkasse namentlich mit Anfangsbestand, Reserve, Verpflichtungen und genehmigten Anlagemitteln an. Weitere Projektlisten können mit `studie.py:109–116` geladen werden. Sie benutzen dieselbe Länderzuordnung. Projektkosten werden im Markt gegen die wirkliche Lieferung abgerechnet und auf Geldgeber verteilt (`modell.py:2203–2224`). Die bereits aus dem allgemeinen Gemeindekonto bezahlte Rechnung steht für eine zusätzliche Anlage nicht erneut zur Verfügung.

Der [Datenabgleich](Abdeckungspruefung.json) hat in vier B2-Exporten 35.898 Länderjahre gelesen und pro Buchungsperiode den Anschluss ohne zusätzlich belegte Städtebuchungen ausgeführt. Neue, tatsächlich belegbare Zahlungen aus den Fonds betragen in diesem Datenstand null. Die mögliche Wirkung der Anlageregel auf Käufe und Produktion bleibt unbekannt. Die archivierten B2-Kurven stammen aus ihren ursprünglichen Läufen. Der Abgleich ersetzt keinen gekoppelten Lauf mit vollständigen Städtebüchern.

## Schnittstelle und Rechenprobe

[Das Stadtbuch](fonds_anschluss.py) verarbeitet je Periode den liquiden Anfangsbestand je identifizierter Stadt, ihre offenen fälligen Verpflichtungen, die Pflichtreserve und ausdrücklich freiwillige Projektaufträge. Eine fällige Forderung, die bereits bezahlt und aus dem Anfangsbestand herausgerechnet wurde, darf im Eingabefeld für offene Verpflichtungen nicht nochmals stehen. Der zulässige Außenbetrag ist ein Drittel des verbleibenden positiven Überschusses, abgerundet auf die kleinste buchbare Einheit. Es gibt keine Mindestanlage. Wer bei mehreren Projekten den Vorrang erhält, steht in der freiwillig übergebenen Auftragsreihenfolge.

Nur eine geprüfte Eignung, ein belegter Empfänger und ein offener Betrag für eine tatsächlich erbrachte Anlageleistung lösen eine Zahlung aus. Im Projektbuch sinkt die offene Rechnung. Das Empfängerkonto wird um den identischen Geldbetrag erhöht. Das Anlagenjournal erfasst die bezahlten Anschaffungskosten. Diese Rechenstufe erzeugt weder Unternehmensanteile noch zusätzliche Güter. Für künftige Beteiligungen bleibt ein eigener geprüfter Eigentumsvorgang mit der EIG‑02-Prüfung nötig. Eine ungeklärte EIG-Einordnung sperrt den Beleg. Bei Anschluss an den Markt sind diese Finanzierungszahlungen mit der bereits gebuchten Rechnung zu verrechnen. Liefermenge und realer Anlagenbestand werden einmalig beim vorhandenen Marktabschluss geführt.

Das [vollständig hypothetische Beispiel](beispiel.json) nutzt die im Kern belegten Ortsnamen. Der Prüfdatensatz nimmt 150 Geldeinheiten, 20 fällige Verpflichtungen und 40 Pflichtreserve an. Der Überschuss beträgt 90, der Außenhöchstbetrag 30. Im Beispiel gehen 30 von Würzburg nach Schweinfurt und 60 in ein lokales Vorhaben. 60 bleiben in der Kasse. Ohne Außenangebot können alle 90 vor Ort angelegt werden. Ohne genehmigte Projekte bleiben alle 150 in der Stadtkasse. Diese Beträge illustrieren die Buchung. Empfänger, Lieferungen und Stadtkassenbeträge sind keine recherchierten Istwerte.

```text
python -B fonds_anschluss.py --test
python -B fonds_anschluss.py beispiel.json
python -B datenpruefung.py --paket PFAD_ZUM_ORIGINALPAKET_1_9_7
```

Für einen dynamischen Weltlauf braucht es je Stadt und Jahr belegte liquiditätswirksame Anfangsbestände, Fälligkeiten und Reserven sowie verfügbare geeignete örtliche und auswärtige Projekte, Zahlungsnachweise und, bei Beteiligungen, das Eigentumsregister. Die Summen der Stadtfonds müssen je Land mit dem vorhandenen Finanzkonto übergeleitet werden. Aus einem Landesbestand allein sind diese Zahlen und der mögliche Effekt auf die Produktion nicht bestimmbar.

## Fällige Beteiligungszeichnung und Folgetermine

[Der erweiterte Anschluss](fortschreiben.py) bucht zwei getrennte Zahlungsgründe. Bei einer bestätigten Lieferrechnung vermindert er die offene Forderung und aktiviert den bezahlten Sachanlagebetrag. Bei einer fälligen geprüften Kapitalzeichnung zahlt der Fonds an den Emittenten und erhält neu ausgegebene Anteile. Die Zeichnung wird im Beteiligungsregister geführt. Ihr Kaufbetrag führt beim Erwerb zu keiner gezählten Güterlieferung. Der Schlussvortrag trennt Kasse, Sachanlagen und Beteiligungen. Die 33-Prozent-Grenze für das auswärtige Eigentum an qualifizierten produktiven Anlagen wird anhand der Kapitalanteile vor und nach der Zeichnung geprüft. Das EIG-Herkunftsgebiet wird gesondert übergeben. Diese Grenze und das Außenlimit des Stadtfonds haben unterschiedliche Bezugsgrößen.

[Zeichnungsbeispiel](zeichnung.json): Eine Würzburger Beispielkasse zahlt 30 an einen Emittenten in Schweinfurt und erhält 15 neue Anteile zu je zwei Einheiten. Der Fonds verwendet damit seine gesamte Außenquote von 30. Beide konkret benannten Städte werden auch im EIG-Register als unterschiedliche Orte behandelt. Die Musterzeichnung beginnt mit null auswärtigen Anteilen bei 100 vorhandenen. Falls vor der Zeichnung bereits 30 von 100 Anteilen auswärtig gehalten werden, können bei denselben Bedingungen nur vier neue Anteile ausgegeben werden. Dann fließen acht Einheiten und nach der Zeichnung liegen 34 von 104 Anteilen auswärts.

Für jeden Folgetermin derselben Tranche liest `--vortrag` die abgeschlossene vorherige JSON-Datei. Der volle Anfangsüberschuss kann nur einmal freigegeben werden. Eine verbrauchte Außenquote lebt durch den nächsten Termin nicht wieder auf. Eine höhere Pflichtreserve oder neu fällige Verpflichtungen beschränken verfügbare Mittel sofort. Ein neuer unabhängiger Überschuss braucht einen separat belegten Mittelzugang und eine Überleitung zur vorhandenen Tranche. Das Modul erlaubt keine automatische Wiedereröffnung derselben Basis. Der Import neuer unabhängiger Tranchen und die Abstimmung unterschiedlicher Fonds gegen dieselbe Rechnung bleiben Aufgaben des übergeordneten Hauptbuchs. Zahlungs- und Forderungskennungen verhindern eine erneute Abrechnung innerhalb des vorgetragenen Journals. Die freiwillige Reihenfolge der tatsächlich genehmigten Projekte ist ein Eingabewert.

```text
python -B fortschreiben.py --test
python -B fortschreiben.py zeichnung.json
python -B fortschreiben.py folgetermin.json --vortrag abgeschlossene_vorperiode.json
```

Die 16 Prüfungen beider Module umfassen auswärtige Zeichnung innerhalb Deutschlands, eigene und fremde EIG-Gebiete, Kassen- und Anteilsgleichheit, einmalige Rechnung, doppelte Zahlungskennung, Folgetermin ohne neuen Überschuss und fehlende geprüfte Vorhaben. Die Wahl einer einmalig identifizierten Tranche ist ein technischer Schutz vor Doppelzählung und schreibt der Stadt keinen Anlagezeitpunkt vor.
