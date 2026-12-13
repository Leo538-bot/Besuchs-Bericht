# Übergabe an den lokalen Coding-Agenten: Word hinzufügen

Auftrag: Erst mit der vom Nutzer bereitgestellten Vorlage eine echte DOCX-Datei
befüllen. Kein erfundenes Layout, keine externen Dienste, kein Upload der Vorlage.
Der aktuelle Stand exportiert ausschließlich JSON. Beispiel: examples/bericht.json.

## Architektur und Einstieg

- app.py: rein lokaler HTTP-Server, statische Allowlist, POST /api/turn, /api/stt,
  /api/tts, /api/export. Keine Nutzerdaten in globale Variablen oder Dateien legen.
- bericht/dialog.py und bericht/llama.py: nur belegte Änderungen an bekannten Feldern.
  KI schlägt nächste Feld-ID vor; die App wählt eine offene Pflichtfrage.
  Keine Textinterpretation in den Word-Exporter verschieben.
- bericht/speech.py: Whisper ASR und Thorsten Kokoro. Netzwerkgrenze in bericht/local.py
  beibehalten. Keine Browser-Speech-API, Cloud oder externe assets.
- felder.json: ID = stabiler technischer Schlüssel, label = sichtbarer Name,
  question = Frage, required = Abschlussbedingung, hint = Extraktionsanweisung.
  Beim Anpassen bisherige IDs möglichst erhalten, Beispiele und Tests aktualisieren.
  Bei inkompatiblen Änderungen schema erhöhen. Die Sonderfrage zu kunde/anlass
  in dialog.question beim Austausch dieser IDs beachten.
- web/app.js hält den Zustand je Tab. Die Exportbuttons stammen dynamisch aus
  GET /api/start → formats. Ein neuer Renderer braucht keine neue UI.

## Vorgehen für den nächsten Schritt

1. Nur lokal eine Kopie der Vorlage untersuchen. Art der Felder feststellen:
   Inhaltssteuerelemente (Tags), MERGEFIELD, Textmarken oder Textplatzhalter?
   Auch Tabellen, Kopf- und Fußzeilen prüfen. Bei unklarer Zuordnung nachfragen.
   Ein explizites Mapping von Feld-ID zu realem Vorlagenfeld anlegen.
2. In bericht/word.py eine Funktion render_docx(report: dict) -> bytes schreiben.
   Das übergebene Objekt hat exakt die Form von examples/bericht.json:
   report["fields"] enthält alle IDs als Strings, leer bei nicht belegten
   optionalen Feldern. Keine Gesprächshistorie, keine Audiodaten. Die Vorlage
   aus einem festen lokalen Projektpfad lesen, nie aus einem Browser-Dateipfad.
   Keine Makros ausführen oder externen Dokumentverweisen folgen.
3. In bericht/export.py render_docx importieren und den Registry-Eintrag ergänzen:

       EXPORTERS["docx"] = (
           "Word speichern",
           "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
           render_docx,
       )

   Behalte JSON als Referenz. build_report validiert die Pflichtfelder für alle
   Formate. Fehlende Vorlage oder Mappingfehler mit verständlichem Invalid melden.
   Namen und vertrauliche Daten nie in Logs oder Fehlermeldungen ausgeben.
4. Keine pauschale XML-Stringersetzung: Word verteilt Text über mehrere Runs.
   Formatierung, Sonderzeichen (& < >), Umlaute, Absätze, Tabellen, leere Werte,
   wiederholte Platzhalter und Kopf-/Fußzeilen testen. Originaldatei unverändert
   lassen. Ergebnis als gültiges OOXML-Paket und in Word auf Layouttreue prüfen.
5. Tests ergänzen und python -B -m unittest discover -s tests -v ausführen.
   Ausschließlich anonymisierte Testdokumente nutzen. Falls neue Bibliotheken
   nötig sind, diese im Dockerfile versioniert installieren und Lizenzen beachten.
   Für eine echte Vorlage ein schreibgeschütztes lokales Volume nutzen, nie ins Image kopieren. Keine realen Berichte,
   Vorlagen, lokalen Adressen oder Zugangsdaten einchecken.

Docker ist ab v0.2 die primäre Betriebsart. Nur freigegebene Projektdateien ins Image aufnehmen. Nach Änderungen docker compose build bericht ausführen. Darkmode über CSS-Variablen und web/theme.js beibehalten, keine Berichtsdaten in localStorage schreiben.
