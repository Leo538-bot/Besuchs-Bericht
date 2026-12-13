"""Freiwilliger lokaler LLM-Test: nur mit python modellcheck.py --start aufrufen."""
import sys
import time
from bericht.dialog import turn, Invalid, ServiceError
from bericht.llama import Llama
from bericht.local import read_config

BASE = {"kunde":"Nordlicht GmbH", "besuchsdatum":"10.12.2026", "ansprechpartner":"Frau Sommer",
        "anlass":"Wartung"}
# Je Fall: Aussage, Vorbelegung, Fokus, erwartete Textteile, Felder die leer bleiben müssen.
CASES = [
    ("Am 10.12.2026 war ich bei der Nordlicht GmbH in Bremen. Mit Frau Sommer sprach ich über die Wartung.",
     {}, "kunde", {"kunde":"Nordlicht","besuchsdatum":"10.12.2026","ansprechpartner":"Sommer",
                    "anlass":"Wartung","ort":"Bremen"}, ["ergebnis","naechste_schritte","frist"]),
    ("Korrektur, die Gesprächspartnerin war Frau Winter, nicht Frau Sommer.",
     BASE, "ergebnis", {"ansprechpartner":"Winter","kunde":"Nordlicht"}, ["ergebnis"]),
    ("Darüber wurde nichts entschieden. Ich schicke am 15.12.2026 das Angebot.",
     BASE, "ergebnis", {"naechste_schritte":"Angebot","frist":"15.12.2026",
                       "besuchsdatum":"10.12.2026"}, []),
    ("Das weiß ich nicht mehr.",
     {"kunde":"Nordlicht GmbH"}, "besuchsdatum", {"kunde":"Nordlicht"}, ["besuchsdatum","frist"]),
    ("Frau Linde.", {"kunde":"Nordlicht GmbH","besuchsdatum":"10.12.2026"},
     "ansprechpartner", {"ansprechpartner":"Linde","kunde":"Nordlicht"}, ["anlass","ergebnis"]),
    ("Der Kunde hat zugestimmt. Es gibt keine weiteren Aufgaben.",
     BASE, "ergebnis", {"ergebnis":"","naechste_schritte":""}, ["frist","verantwortlich"]),
]


def check(extract):
    passed = 0
    for i, (text, before, focus, expected, empty) in enumerate(CASES, 1):
        print(f"\n{i}. {text}")
        started = time.monotonic()
        try:
            row = turn({"action":"answer","values":before,"focus":focus,"text":text}, extract)
        except (Invalid, ServiceError) as e:
            print("Fehler:", e)
            continue
        values = row["values"]
        errors = [k for k,v in expected.items() if not values.get(k) or v.casefold() not in values[k].casefold()]
        errors += [k for k in empty if values.get(k)]
        errors += [k for k in before if k not in expected and before[k] != values.get(k)]
        if i == 2 and "sommer" in values.get("ansprechpartner","").casefold():
            errors.append("alter Name")
        print(f"{time.monotonic() - started:.2f} s", values)
        print("Rückfrage:", row["question"])
        print("Prüfen: " + ", ".join(errors) if errors else "Plausibilitätstest OK")
        passed += not errors
    print(f"\n{passed}/{len(CASES)} Fälle ohne auffälligen Feldwert.")
    print("Nur Stichprobe. Bedeutungen, Zusagen und Rückfragen bitte selbst prüfen.")
    return passed


if __name__ == "__main__":
    if sys.argv[1:] != ["--start"]:
        raise SystemExit("Mit --start werden sechs erfundene Beispiele an das konfigurierte lokale LLM geschickt.")
    cfg = read_config()["llm"]
    print(cfg["model"], cfg["base_url"])
    check(Llama(cfg))
