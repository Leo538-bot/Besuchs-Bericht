"""Stabile Schnittstelle für den späteren Word-Adapter. Keine Gesprächshistorie."""
import json
from .dialog import FIELDS, SPEC, Invalid, missing, values_from


def build_report(values):
    values = values_from(values)
    if missing(values):
        raise Invalid("Für den Abschluss fehlen noch Pflichtfelder.")
    return {"schema": SPEC["schema"], "fields": {key: values.get(key, "") for key in FIELDS}}


def render_json(report):
    return (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


# Schlüssel = Dateiendung. Tupel: Beschriftung, MIME-Typ, Renderer(report) -> bytes
EXPORTERS = {"json": ("JSON speichern", "application/json", render_json)}


def export_file(values, fmt):
    if not isinstance(fmt, str) or fmt not in EXPORTERS:
        raise Invalid("Unbekanntes Exportformat.")
    _, mime, render = EXPORTERS[fmt]
    return mime, render(build_report(values))
