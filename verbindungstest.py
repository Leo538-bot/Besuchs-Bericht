"""Nur bei bewusstem Start: Testdaten an die drei konfigurierten lokalen Dienste."""
from bericht.dialog import Invalid, ServiceError, turn
from bericht.llama import Llama
from bericht.local import read_config
from bericht.speech import synthesize, transcribe

SAMPLE = "Heute war ich bei der Firma Nordlicht in Bremen und sprach mit Frau Sommer über die Wartung."


def main():
    cfg = read_config()
    for name in ("llm", "stt", "tts"):
        print(name.upper(), (cfg[name] or {}).get("base_url", "deaktiviert"))
    print("Dieser Test sendet nur einen erfundenen Besuch an die angezeigten Dienste.")
    if input("Test starten? (j/N) ").strip().lower() not in ("j", "ja"):
        return
    text = SAMPLE
    if cfg["tts"]:
        try:
            print("1. Kokoro erzeugt Testaudio ...")
            mime, clip = synthesize(cfg["tts"], SAMPLE)
            print("Kokoro:", mime, len(clip), "Bytes")
        except (Invalid, ServiceError) as error:
            print(error)
        else:
            if cfg["stt"]:
                try:
                    print("2. Whisper transkribiert das Testaudio ...")
                    text = transcribe(cfg["stt"], clip, mime)
                    print("Whisper:", text)
                except (Invalid, ServiceError) as error:
                    print(error)
    if text == SAMPLE:
        print("Testtext:", text)
    print("3. llama.cpp ordnet die Angaben zu ...")
    try:
        step = turn({"action": "answer", "text": text}, Llama(cfg["llm"]))
    except (Invalid, ServiceError) as error:
        print(error)
        return
    for key, value in step["values"].items():
        print(f"  {key}: {value}")
    print("Rückfrage:", step["question"])
    if len(step["changed"]) < 2:
        print("Achtung: Keine Mehrfachzuordnung. Modell und Einstellungen prüfen.")


if __name__ == "__main__":
    main()
