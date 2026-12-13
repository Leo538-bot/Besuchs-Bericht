import json
import unittest
from bericht.dialog import turn, Invalid, ServiceError, REQUIRED, FIELDS
from bericht.export import export_file
from bericht.local import endpoint


def extract(*args):
    return {"updates": [
        {"field": "kunde", "quote": "Nord AG", "value": "Nord AG"},
        {"field": "ansprechpartner", "quote": "Frau Weiß", "value": "Frau Weiß"},
        {"field": "anlass", "quote": "Wartung", "value": "Wartung"}
    ], "next_field": "ergebnis"}


def answer(**state):
    return turn(dict(**state, action="answer", text="Bei Nord AG mit Frau Weiß zur Wartung."), extract)


class DialogTest(unittest.TestCase):
    def test_many_fields_and_context(self):
        step = answer()
        self.assertEqual(step["values"], {"kunde": "Nord AG", "ansprechpartner": "Frau Weiß", "anlass": "Wartung"})
        self.assertEqual(step["focus"], "ergebnis")
        self.assertEqual(step["missing"], ["besuchsdatum", "ergebnis", "naechste_schritte"])

    def test_ignore_already_filled_focus(self):
        self.assertEqual(answer(values={"ergebnis": "Passt."})["focus"], "besuchsdatum")

    def test_skip_and_return(self):
        step = turn({**answer(), "action": "skip"}, None)
        self.assertEqual(step["focus"], "besuchsdatum")
        for key in ["besuchsdatum", "naechste_schritte"]:
            step = turn({**step, "action": "edit", "field": key, "value": "Eintrag"}, None)
        self.assertEqual(step["focus"], "ergebnis")
        self.assertEqual(step["later"], [])

    def test_correction(self):
        step = turn({**answer(), "action":"answer", "text":"Korrektur, es war Herr Braun."},
                    lambda *a: {"updates":[{"field":"ansprechpartner","quote":"Herr Braun","value":"Herr Braun"}]})
        self.assertEqual(step["values"]["ansprechpartner"], "Herr Braun")
        self.assertEqual(step["values"]["kunde"], "Nord AG")

    def test_no_guess(self):
        step = turn({**answer(), "action":"answer", "text":"Weiß nicht."}, lambda *a: {"updates":[]})
        self.assertEqual(step["focus"], "ergebnis")
        self.assertEqual(step["changed"], [])
        self.assertTrue(step["note"])

    def test_wrong_evidence_or_unknown_field(self):
        for key in ["anlass", "erfunden"]:
            with self.assertRaises(ServiceError):
                turn({"action":"answer","text":"Nord"}, lambda *a: {"updates":[
                    {"field":"kunde","value":"Nord","quote":"Nord"},
                    {"field":key,"value":"X","quote": "Süd" if key == "anlass" else "Nord"}]})

    def test_completion_and_reopen(self):
        step = answer(values={"ergebnis":"OK","naechste_schritte":"Keine","besuchsdatum":"12.12.2026"})
        self.assertIsNone(step["focus"])
        self.assertFalse(step["missing"])
        step = turn({**step, "action":"edit", "field":"kunde", "value":""}, None)
        self.assertEqual(step["focus"], "kunde")
        self.assertNotIn("worum", step["question"])

    def test_invalid_key_or_too_long(self):
        for data in [dict(values={"secret":"x"}),dict(text="x"*6001),dict(text=""),dict(text=1)]:
            with self.assertRaises(Invalid):
                turn({"action":"answer", **data}, extract)

    def test_export(self):
        with self.assertRaises(Invalid):
            export_file({"kunde":"A"}, "json")
        mime, data = export_file({k:"Prüfung" for k in REQUIRED}, "json")
        report = json.loads(data)
        self.assertEqual(mime, "application/json")
        self.assertEqual(set(report), {"schema", "fields"})
        self.assertEqual(list(report["fields"]), list(FIELDS))
        self.assertEqual(report["fields"]["ort"], "")

    def test_endpoints(self):
        for url in ["https://example.com","http://8.8.8.8","http://169.254.169.254",
                    "file:///test","http://user@127.0.0.1","http://[::ffff:8.8.8.8]"]:
            with self.assertRaises(ValueError):
                endpoint(url)
        for url in ["http://localhost:9000","http://10.2.3.4:8000","https://[::1]/v1"]:
            endpoint(url)
