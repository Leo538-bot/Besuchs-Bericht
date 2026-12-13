"""Zustandslose Dialogregeln. Das LLM schlägt nur belegte Änderungen und einen Fokus vor."""
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "felder.json").read_text(encoding="utf-8"))
FIELDS = {field["id"]: field for field in SPEC["fields"]}
REQUIRED = [key for key, field in FIELDS.items() if field["required"]]
MAX_VALUE = 2400
if (len(FIELDS) != len(SPEC["fields"]) or not REQUIRED or
        any(not re.fullmatch("[a-z][a-z0-9_]*", key) or not field["question"].strip()
            or not field["label"].strip() or not isinstance(field["required"], bool)
            for key, field in FIELDS.items())):
    raise ValueError("felder.json: IDs, Pflichtfelder oder Fragen prüfen.")


class Invalid(ValueError):
    """Eingabefehler, dessen Text in der Oberfläche angezeigt werden darf."""


class ServiceError(Exception):
    """Sichere Meldung ohne fremde Serverantwort oder Besuchsdaten."""


def clean(value, limit=MAX_VALUE):
    if not isinstance(value, str) or len(value) > limit or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", value):
        raise Invalid(f"Ungültiger Text. Maximal {limit} Zeichen verwenden.")
    return value.strip()


def values_from(data):
    if not isinstance(data, dict) or data.keys() - FIELDS.keys():
        raise Invalid("Unbekannte Berichtsfelder.")
    return {k: clean(v) for k, v in data.items() if clean(v)}


def missing(values):
    return [k for k in REQUIRED if not values.get(k)]


def next_focus(values, later, suggested=""):
    # Aufgeschobene Pflichtfragen erst am Schluss erneut anbieten.
    open_keys = missing(values)
    available = [k for k in open_keys if k not in later]
    if not available:
        later.clear()
        available = open_keys
    if not available:
        return None
    if suggested in available:
        return suggested
    return available[0]


def question(focus, values):
    if focus is None:
        return "Alle Pflichtfelder sind ausgefüllt. Möchtest du noch etwas ergänzen oder den Bericht prüfen?"
    if focus == "kunde" and values.get("anlass"):
        return "Bei welchem Kunden warst du?"
    return FIELDS[focus]["question"]


def result(values, later, suggested="", changed=(), note=""):
    focus = next_focus(values, later, suggested)
    return dict(values=values, later=later, focus=focus, changed=list(changed),
                missing=missing(values), question=question(focus, values), note=note)


def normalized(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def apply_proposal(values, utterance, proposal):
    """Nur bekannte Felder mit Fundstelle im aktuellen Satz; alles atomar prüfen."""
    error = ServiceError("Modellantwort nicht verwertbar. Bitte erneut versuchen oder Felder direkt bearbeiten.")
    if not isinstance(proposal, dict) or not isinstance(proposal.get("updates"), list):
        raise error
    source = " " + normalized(utterance) + " "
    patch = {}
    for item in proposal["updates"]:
        if not isinstance(item, dict):
            raise error
        try:
            key = clean(item.get("field"))
            value = clean(item.get("value"))
            quote = normalized(clean(item.get("quote"), 6000))
        except Invalid:
            raise error from None
        if key not in FIELDS or key in patch or not value:
            raise error
        if not quote or f" {quote} " not in source:
            raise ServiceError("Ein Textbeleg passt nicht zur Antwort. Nichts übernommen. Bitte anders formulieren.")
        patch[key] = value
    changes = {k: v for k, v in patch.items() if values.get(k) != v}
    values.update(changes)
    return changes


def turn(data, extract):
    values = values_from(data.get("values", {}))
    later = data.get("later", [])
    if not isinstance(later, list) or not all(isinstance(k, str) and k in REQUIRED for k in later):
        raise Invalid("Ungültige Rückstellung.")
    later = list(dict.fromkeys(k for k in later if k not in values))
    focus = next_focus(values, later, data.get("focus"))
    action = data.get("action")
    if action == "edit":
        key = data.get("field")
        if not isinstance(key, str) or key not in FIELDS:
            raise Invalid("Unbekanntes Feld.")
        value = clean(data.get("value"))
        if value:
            values[key] = value
        else:
            values.pop(key, None)
        return result(values, [k for k in later if k != key], focus, [key], "Feld aktualisiert.")
    if action == "skip" and focus:
        later.append(focus)
        note = ("Diese Angabe fehlt noch für den Abschluss." if len(missing(values)) == 1
                else "Darauf kommen wir später zurück.")
        return result(values, later, note=note)
    if action != "answer":
        raise Invalid("Unbekannte Aktion.")
    text = clean(data.get("text"), 6000)
    if not text:
        raise Invalid("Bitte eine Antwort eingeben.")
    proposal = extract(text, values.copy(), focus, question(focus, values), date.today().isoformat())
    changes = apply_proposal(values, text, proposal)
    later = [k for k in later if k not in values]
    suggested = proposal.get("next_field") if changes else focus
    note = "" if changes else "Ich konnte keine neue Angabe sicher zuordnen. Bitte formuliere es noch einmal."
    return result(values, later, suggested, changes, note)
