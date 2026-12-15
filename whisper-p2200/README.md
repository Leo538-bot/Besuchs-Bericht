# whisper.cpp für die Quadro P2200

Dieser Ordner ist eigenständig. Nur **whisper-p2200/** auf den Linux-Server kopieren.
Die Besuchsbericht-App, Qwen4 und die Sprachausgabe werden nicht verändert oder gestartet.

## Schnellstart

Im kopierten Ordner ausführen (Beispiel-IP durch die LAN-IP des Servers ersetzen):

```bash
sudo bash start.sh 192.168.1.20
sudo docker compose logs -f whisper
```

Ohne IP startet der Dienst beim ersten Aufruf nur auf localhost. Bei weiteren Starts
`sudo bash start.sh` verwenden. Das Skript legt die lokale `.env` einmalig an.
Standardport **9001**, damit der alte Dienst auf 9000 erreichbar bleibt.
Der Build und der erste Modelldownload brauchen Internet. Bei Nutzung der App auf
demselben Linux-Host reicht die lokale Bindung. In der **App** dann
`STT_BASE_URL=http://127.0.0.1:9001` konfigurieren und die App neu erstellen.
Die App verwendet den Pfad `/asr` selbst. Für separate Rechner die gewählte
LAN-IP statt 127.0.0.1 verwenden. Kein Passwort oder TLS: nur in einem
vertrauenswürdigen Netz betreiben.

## Voraussetzungen

Linux x86-64, Docker Engine mit BuildKit und Compose ab 2.17 (dockerfile_inline),
NVIDIA-Treiber für Pascal und CUDA 12.6 (z. B. R580 mit Pascal-Unterstützung),
NVIDIA Container Toolkit für Docker, bash, iproute2, Internet für den ersten Build und Modelldownload.
Für den ersten Build ausreichend freien Platz im Docker-Datenverzeichnis einplanen
(idealerweise 20 GB oder mehr): das CUDA-Entwicklungsimage ist nur für den Bau nötig,
bleibt aber eventuell im Build-Cache. Der Bau mit 2 parallelen Jobs kann länger dauern.
Das aktuelle Standard-Image main-cuda enthält keinen sm_61-Code für die P2200.

## 1. Alternative zum Schnellstart: manuell einrichten

Im Unterordner mit dieser compose.yaml:

    nvidia-smi -L
    sudo docker compose version
    ip -br -4 addr
    bash setup.sh 192.168.1.20
    sudo docker compose config --quiet
    sudo docker compose up -d --build
    sudo docker compose logs -f whisper

Beispiel-IP durch die eigene private IPv4-Adresse dieses Linux-Servers ersetzen.
Nur lokal: bash setup.sh ohne IP. Das Skript erzeugt die .env, überschreibt sie nicht.
Ohne Skript kann man die .env von Hand erstellen:

    P2200_UUID=GPU-hier-die-vollstaendige-UUID-der-P2200-einsetzen
    WHISPER_IP=127.0.0.1
    WHISPER_PORT=9001

Die UUID aus nvidia-smi -L inklusive GPU- verwenden. Bei einer VM muss die P2200
im Gast sichtbar sein. Der Container erwartet genau eine Quadro P2200. CUDA0
im Container meint die einzige durchgereichte GPU, nicht zwingend GPU 0 auf dem Host.
Qwen4 sollte seinerseits nur die T4 sehen. Die Compose-Datei ändert keinen anderen Dienst.
Kein API-Key, kein TLS: nur in einem vertrauenswürdigen LAN mit passender Firewall
freigeben, keinesfalls ins Internet. Den bisherigen Dienst zunächst weiterlaufen lassen,
sofern er nicht selbst den VRAM der P2200 belegt.

## 2. Test

    sudo docker compose exec whisper nvidia-smi -L
    sudo docker compose logs whisper | grep -Ei 'GPU:|CUDA|backend'
    curl -fsS http://192.168.1.20:9001/health
    curl -fsS -F 'audio_file=@aufnahme.webm' 'http://192.168.1.20:9001/asr?task=transcribe&language=de&encode=true&output=json'

IP und Dateinamen ersetzen. Die Antwort sollte ein JSON-Objekt mit text enthalten.
Der Besuchsbericht-Aufruf wird unterstützt, nicht die gesamte Whisper-ASR-API:
feste deutsche Transkription, JSON, Multipart audio_file oder file. Keine Sprachsynthese.
Die normale whisper.cpp-Route /inference wird durch /asr ersetzt.
FFmpeg konvertiert Browseraufnahmen im temporären Verzeichnis.
Das Volume whisper-p2200-models bleibt nach docker compose down erhalten.
Kein down -v: Das löscht die Gewichte. Modell auf der SSD, beim Start neu in VRAM geladen.

## 3. Wechsel und Rückweg

Nach erfolgreichem Test die STT-URL in der App auf http://SERVER-IP:9001 ändern
oder ausschließlich den alten STT-Container stoppen, WHISPER_PORT=9000 in .env
setzen und sudo docker compose up -d im neuen Ordner aufrufen. Nicht den Qwen4-
oder TTS-Dienst stoppen. Für den Rückweg sudo docker compose down im neuen Ordner,
alten STT-Dienst wieder starten und ggf. URL zurücksetzen.

## Grundlage

whisper.cpp v1.9.6 (MIT, https://github.com/ggml-org/whisper.cpp),
CUDA 12.6.3, Large-v3-Turbo Q8_0 (https://huggingface.co/ggerganov/whisper.cpp).
Quellarchiv und Modell mit SHA-256 geprüft. Anpassungen im Inline-Dockerfile:
zusätzliches Upload-Feld, /load deaktiviert, FFmpeg auf Dateiprotokoll beschränkt,
Abbruch bei fehlender GPU-Initialisierung. Kein offizieller Upstream-Build.
