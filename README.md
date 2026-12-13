# Besuchsbericht · 0.2.0

Lokale Einzelplatz-App für ein geführtes Gespräch mit frei formulierbaren Antworten.
Sie läuft im Browser auf dem eigenen PC. Kein Cloud-Modell, keine Browser-Spracherkennung,
keine Webfonts, keine externen Skripte und kein Nachladen von KI-Modellen durch die App.
Die lokalen Inferenzdienste können bereits laufen oder als eigene Docker-Container gestartet werden.
Die Word-Vorlage ist bewusst noch nicht integriert; siehe AGENTS.md.

## Docker unter Linux/amd64 – empfohlen

Voraussetzung: Docker Engine mit Compose v2 und Bash. ZIP entpacken und in den
Ordner besuchsbericht wechseln. Das große ZIP enthält das App-Image
besuchsbericht-0.2.0.tar.gz, aber **keine KI-Modelle**. Das kleine Quellen-ZIP
baut das App-Image beim ersten Start aus dem Dockerfile (Internet für das
Basisimage). start.sh verwendet ein bereits geladenes Image gleichen Namens.
Keine Python-Installation auf dem Host notwendig.

### Wenn Whisper :9000 und Kokoro :8000 bereits laufen

**Variante A: llama.cpp läuft auch schon.** Datei .env.example nach .env kopieren
(nicht über vorhandene Einstellungen kopieren). LLM_MODEL auf die tatsächliche
ID von /v1/models setzen, z. B. qwen3-4b oder qwen4-35b-a3b. Standard im
Compose-Projekt ist qwen3-8b. Liegen Dienste auf anderen Rechnern, die jeweiligen
privaten IP-Adressen in .env eintragen. Das Projekt verwendet im Linux-Hostnetz
die gleichen Loopback-Adressen wie der Docker-Host.

    cp -n .env.example .env
    nano .env
    bash start.sh app

**Variante B: nur der LLM-Dienst fehlt.** Bei freiem Port 8080 und freier GPU:

    bash start.sh llm

Das lädt das offizielle Qwen3-8B-Q4_K_M.gguf einmalig (5.027.783.488 Bytes,
feste Revision, SHA-256-Prüfung, Wiederaufnahme über .part, curl und sha256sum).
Die Datei kann auch vorab unter models/Qwen3-8B-Q4_K_M.gguf abgelegt werden.
Der Alias dieses Dienstes ist qwen3-8b. LLM_MODEL und LLM_BASE_URL auf den
Voreinstellungen belassen. Voraussetzung: NVIDIA-Treiber für das CUDA-12.8-Image,
NVIDIA Container Toolkit und eine geeignete GPU, z. B. Tesla T4.
Keinen zweiten großen LLM-Server gleichzeitig auf derselben 16-GB-Karte starten.

### Wenn noch keine Dienste laufen

    bash start.sh voll

Startet die App, llama.cpp auf der GPU sowie Faster Whisper small (CPU, Int8)
und Thorsten Kokoro (CPU). Nur für freie Ports 8080, 9000 und 8000.
Falls nur die Sprachdienste fehlen: bash start.sh sprache (mit schon laufendem
llama.cpp und korrekter LLM_MODEL). Die Dienste ohne GPU brauchen kein CUDA.
Bestehende Fremdcontainer werden nicht ersetzt. Pro Host nur eine Variante
gleichzeitig verwenden. Vor einem Profilwechsel die bisherige Variante mit
docker compose --profile voll down stoppen, ohne -v.

Die optionalen Dienst-Images und Sprachmodelle werden beim ersten Start aus
dem Internet geladen. Es werden dafür keine Berichtsdaten benötigt.
Sprachmodelle liegen in Docker-Volumes. Für den Offlinebetrieb nach erfolgreichem
Erststart HF_HUB_OFFLINE=1 in .env setzen, dasselbe Profil erneut starten,
ausgehende Verbindungen der Modellcontainer bei Bedarf zusätzlich unterbinden
und die Funktion prüfen. Kein automatischer Cloud-Fallback.

### Zugriff und Kontrolle

- Auf dem Docker-Host: http://127.0.0.1:8765/ . Kein öffentliches Port-Mapping
  der Web-App. Auf dem PC im LAN, z. B. in Windows PowerShell, Tunnel öffnen:

      ssh -N -L 8765:127.0.0.1:8765 BENUTZER@IP-DES-DOCKER-HOSTS

  Fenster offen lassen und auf diesem PC http://127.0.0.1:8765/ öffnen.
  Mikrofon braucht Loopback oder vertrauenswürdiges HTTPS. Nicht die LAN-IP
  direkt per HTTP verwenden. Für eine andere Portnummer REPORT_PORT und
  beide Tunnelports einheitlich ändern.
- Optional: bereits vorhandenen internen TLS-Reverse-Proxy auf demselben Host
  nutzen. REPORT_HTTPS_ORIGIN exakt z. B. https://bericht.intern setzen.
  Host und Origin unverändert durchreichen, Pfad /, Ziel http://127.0.0.1:8765,
  Upload-Limit mindestens 12 MB, Timeout mindestens 110 Sekunden. **Zugang
  im Proxy absichern**, da die Einzelplatz-App keine Benutzerverwaltung hat.
  Kein öffentlicher Tunnel. Keine Freigabe der Modellports ins Internet.
- Oben das Monitorsymbol öffnen: System, Hell oder Dunkel. Nur diese Einstellung
  wird im Browser dauerhaft gespeichert. Die App speichert keine Entwürfe.
- docker compose --profile voll ps und docker compose --profile voll logs --tail=40
  zeigen Containerstatus und Startmeldungen. Der Healthcheck der App prüft
  nur den Webserver. Bis zur Modellbereitschaft kann es länger dauern.
- Optional mit erfundenen Testdaten, nachdem die Dienste laufen:

      docker compose exec bericht python verbindungstest.py
      docker compose exec -T bericht python - --start < modellcheck.py

  Der zweite Befehl reicht das lokale Testskript über stdin in den App-Container.
  Es prüft sechs Beispiele auf Feldzuordnung, Korrekturen und fehlende Werte,
  zeigt Antwortzeiten und Rückfragen. Keine echte Kundendatei erforderlich.
  Synonyme und Datumsformate können Fehlalarme auslösen. Keine Qualitätsgarantie.
- Bei Quellcodeänderungen das Image explizit neu bauen:
  docker compose build bericht && docker compose up -d --no-deps bericht
  (auch nach Änderungen am Feldkatalog oder an der Word-Integration).
- Die App kann alternativ direkt per docker load -i besuchsbericht-0.2.0.tar.gz
  und docker compose up -d gestartet werden. Profile: --profile llm,
  --profile sprache oder --profile voll jeweils vor up. Bei llm/voll vorher
  bash modell-laden.sh ausführen. Docker Desktop ist nicht Zielplattform;
  Hostnetz ist dort nicht standardmäßig aktiv.

## Modellwahl für 16 GB

Vorschlag für einen aktiven Dialog: [Qwen3-8B Q4_K_M](https://huggingface.co/Qwen/Qwen3-8B-GGUF)
mit 8192 Tokens, einem Slot und ohne Thinking. Die App liefert je Runde die Frage,
die Felddefinitionen, die befüllten Werte und die neue Aussage statt des ganzen
Transkripts. 4,68 GiB Gewichte + 1,125 GiB FP16-KV (36 Schichten, 8 KV-Köpfe,
128 Dimensionen, K und V, 8192 Tokens), zuzüglich CUDA und Arbeitsbereich.
7–9 GiB sind ein Planwert, kein Messergebnis. Bei außergewöhnlich langen Eingaben
kürzer diktieren oder 16384 Tokens mit entsprechend mehr KV-Speicher testen.
Prüfe mit nvidia-smi unter Last. Für die Kombination mit GPU-Whisper Reserve lassen.

Das bestehende Qwen3-4B-Instruct-2507 kann für einfache Angaben genügen.
Erst auf 14B wechseln, wenn Fehler bei gutem Transkript trotz passender
Feldhinweise und 8B wiederholt auftreten und ausreichend Speicher bleibt.
Bei falschen Namen schon im Transkript zuerst Whisper und das Mikrofon prüfen.
Mit demselben modellcheck.py und typischen anonymisierten Dialogen vergleichen;
ein 35B-MoE passt trotz weniger aktiver Parameter nicht vollständig in 16 GB.

## Alternativ ohne Docker: Windows x64

1. ZIP **vollständig entpacken**. Das Docker-Paket enthält kein Python für Windows. Für den nativen Start Python 3.10+ installieren.
2. **Einrichten.cmd** starten. Pro Dienst entweder die IP ohne Port eingeben
   (Standardports unten) oder die volle Basis-URL. Die Modell-ID muss zu llama.cpp passen.
   Eingabetaste behält den Vorschlag. Bei allen Diensten auf demselben PC reicht die Voreinstellung.
   Laufen die Dienste in derselben VM, dreimal deren private IP eingeben.
3. Optional **Verbindungstest.cmd** starten. Erst nach Bestätigung wird ein erfundener
   Satz über Kokoro → Whisper → llama.cpp geschickt. Wenn Audio nicht verfügbar ist,
   läuft der LLM-Test mit dem Beispieltext. Kein Mikrofontest.
4. **Start.cmd** doppelklicken. Falls sich der Browser nicht öffnet:
   http://127.0.0.1:8765/ direkt in einem aktuellen Edge oder Chrome öffnen.
   Das Konsolenfenster offen lassen. Beenden mit Strg+C. Nach Änderungen neu starten.

## Aus dem Quellcode (Windows, Linux, macOS)

Python 3.10+ mit Standardbibliothek; kein pip, Docker oder npm für die App nötig.
Im Projektordner ausführen (unter Windows entsprechend py -3):

    python3 einrichten.py
    python3 verbindungstest.py   # freiwillig
    python3 app.py               # optional --port 8766 --no-browser

Kein Doppelklick auf web/index.html. Die Oberfläche benötigt das lokale Backend.
Bei einem Server den oben beschriebenen SSH-Tunnel oder einen internen HTTPS-Proxy verwenden.

## So funktioniert das Gespräch

- „Vorlesen“ einschalten: Kokoro spricht die erste und alle weiteren Fragen.
- „Aufnehmen“ klicken, Mikrofon erlauben, frei erzählen. „Stopp & senden“ drücken.
  Nach zwei Minuten wird automatisch gesendet. „Verwerfen“ bricht ohne Versand ab.
  Keine Daueraufnahme. Pro Antwort eine Aufnahme. Alternativ Text und Enter,
  Zeilenumbruch mit Umschalt+Enter. Bei LLM-Fehler bleibt der Text im Eingabefeld.
- Beispiel: „Gestern war ich bei der Nordlicht GmbH in Bremen. Mit Frau Sommer
  habe ich über die Wartung gesprochen. Sie möchte zwei Varianten. Ich sende
  das Angebot bis Freitag.“ Auch Angaben zu noch nicht gestellten Fragen zählen.
- Für Korrekturen z. B. „Korrektur, die Gesprächspartnerin hieß Frau Winter.“
  Alternativ jedes Feld im Entwurf anklicken und bearbeiten, auch ohne Modelldienst.
  „Rückgängig“ macht die letzte Runde rückgängig. „Später beantworten“ stellt eine Frage zurück.
- Nach allen Pflichtangaben: „Bericht prüfen“ → „JSON speichern“.
  Inhalte fachlich kontrollieren. Die App prüft Zitatstellen, nicht die Wahrheit
  oder korrekte Zuordnung einer Angabe. Pflichtfeld bedeutet nicht leer, keine Datumsvalidierung.
- **Nicht neu laden, bevor du exportiert hast.** Entwurf und Verlauf bleiben im Tab,
  kein automatisches Speichern und kein erneutes Einlesen. Der Export enthält nur die Felder.

## Dienste und Datenschutz

Außerhalb von Docker ersetzt config.local.json (durch Einrichten erzeugt) config.json vollständig. Unter Compose gelten die Umgebungsvariablen aus compose.yaml bzw. .env.
stt oder tts auf null setzen zum Deaktivieren. Keine Schlüssel nötig, keine Cloud-APIs.

- llama.cpp: http://127.0.0.1:8080/v1 · POST /chat/completions mit response_format
  json_schema, Modell qwen4-35b-a3b oder ID laut /v1/models. Erhält Feldschema, Datum
  des App-Rechners, letzte Frage, aktuelle Antwort und bisherige Feldwerte, nicht das Audio.
- [Whisper ASR](https://github.com/ahmetoner/whisper-asr-webservice/blob/main/docs/endpoints.md):
  http://127.0.0.1:9000 · POST /asr?task=transcribe&language=de&encode=true&output=json,
  Multipart-Feld audio_file. Erwartet text im JSON. Browseraufnahme meist WebM/Opus.
- [Thorsten-Voice Kokoro](https://hub.docker.com/r/thorstenvoice/kokoro-tts):
  http://127.0.0.1:8000 · POST /tts mit text und speed (0 < speed ≤ 2), Antwort WAV.
  Erhält nur die vorzulesende Assistentenfrage mit ggf. kurzem Hinweis.

Die App bindet nur an 127.0.0.1. Als Ziele sind localhost, Loopback und private IPs
(RFC 1918, IPv6 ULA) erlaubt. Keine HTTP-Proxys oder Redirects. Nur eigene,
vertrauenswürdige lokale Modelldienste eintragen. Prüfe, dass diese selbst offline
arbeiten; etwaige Modell-Downloads der Container vorab abschließen.
HTTP im LAN ist **unverschlüsselt**. Für sensible Daten Loopback, lokale Tunnel
oder HTTPS mit vertrauenswürdigem Zertifikat verwenden. Keine Ports ins Internet öffnen.
Die App schreibt keine Audio- oder Gesprächsdateien und keine Inhaltslogs.
Browser, Betriebssystem, externe Modelldienste und Downloadordner haben eigene
Aufbewahrungsregeln. Vor echten Besuchen diese und die Zugriffsrechte prüfen.

## Tests

    python3 -B -m unittest discover -s tests -v

Alle Tests nutzen ausschließlich lokale Testdaten und simulierte Dienste.
Das prüft die Dialogregeln und die HTTP-Verträge, nicht die Qualität realer Modelle.
