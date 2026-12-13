"""Interaktive Ersteinrichtung ohne Verbindung zu einem Modelldienst."""
import json
from bericht.dialog import ROOT
from bericht.local import endpoint, read_config

if __name__ == "__main__":
    cfg = read_config()
    print("Nur lokale Adressen. Eingabetaste behält den angezeigten Wert.")
    print("Beispiel: http://192.168.1.50:9000  |  '-' deaktiviert einen Sprachdienst.")
    for key, label, default in [("llm", "llama.cpp inklusive /v1", 8080),
                                ("stt", "Whisper ASR", 9000), ("tts", "Thorsten Kokoro", 8000)]:
        item = cfg[key] or {}
        old = item.get("base_url", "-")
        while True:
            url = input(f"{label} [{old}]: ").strip() or old
            if key != "llm" and url == "-":
                cfg[key] = None
                break
            if "://" not in url:
                url = f"http://{url}:{default}" + ("/v1" if key == "llm" else "")
            try:
                endpoint(url)
            except ValueError as exc:
                print(exc)
                continue
            item["base_url"] = url
            cfg[key] = item
            break
        if key == "llm":
            item["model"] = input(f'Modell-ID [{item["model"]}]: ').strip() or item["model"]
    dest = ROOT / "config.local.json"
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    temp.replace(dest)
    print("Gespeichert in config.local.json. App neu starten.")
