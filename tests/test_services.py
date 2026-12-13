"""Loopback-Gegenstellen statt echter Modelle. Keine Downloads oder Kundendaten."""
import http.client
import io
import json
import threading
import unittest
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app import create_server


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.calls.append((self.path, raw))
        mime = "application/json"
        if self.path.startswith("/asr?"):
            content = b'{"text":"Nord AG, Frau Weiss, Wartung."}'
        elif self.path == "/tts":
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                w.writeframes(bytes(3200))
            content = buf.getvalue()
            mime = "audio/wav"
        elif self.path == "/v1/chat/completions":
            args = json.loads(raw)
            text = json.loads(args["messages"][1]["content"])["antwort"]
            if text == "Fehler":
                self.send_error(503)
                return
            if text == "Umleitung":
                self.send_response(307)
                self.send_header("Location", "/nicht-folgen")
                self.end_headers()
                return
            values = {"kunde":"Nord AG","ansprechpartner":"Frau Weiss","anlass":"Wartung"}
            updates = [{"field":k,"value":v,"quote":v} for k,v in values.items() if v in text]
            proposal = {"updates":updates, "next_field":"ergebnis"}
            content = json.dumps({"choices":[{"message":{"content":json.dumps(proposal)}}]}).encode()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(content)


def servers():
    mock = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    mock.calls = []
    host = f"http://127.0.0.1:{mock.server_port}"
    cfg = {"llm":{"base_url":host+"/v1","model":"test"},
           "stt":{"base_url":host},"tts":{"base_url":host,"speed":0.95}}
    app = create_server(cfg)
    for service in [mock, app]:
        threading.Thread(target=service.serve_forever, daemon=True).start()
    return app, mock


class Services(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.mock = servers()

    @classmethod
    def tearDownClass(cls):
        for server in (cls.app, cls.mock):
            server.shutdown()
            server.server_close()

    def call(self, path, data, status=200, **headers):
        conn = http.client.HTTPConnection(self.app.authority)
        audio = isinstance(data, bytes)
        headers["Content-Type"] = "audio/webm" if audio else "application/json"
        conn.request("POST", "/api/"+path, data if audio else json.dumps(data), headers)
        res = conn.getresponse()
        raw = res.read()
        conn.close()
        self.assertEqual(res.status, status, raw[:90])
        return raw if res.getheader("Content-Type") == "audio/wav" else json.loads(raw)

    def test_speech_to_answer_to_voice(self):
        text = self.call("stt", b"test-audio")["text"]
        path, audio = self.mock.calls[-1]
        self.assertEqual(path, "/asr?task=transcribe&language=de&encode=true&output=json")
        self.assertIn(b'name="audio_file"', audio)
        self.assertIn(b"\r\n\r\ntest-audio\r\n--", audio)
        step = self.call("turn", {"action":"answer","text":text})
        self.assertEqual(len(step["changed"]), 3)
        self.assertEqual(step["focus"], "ergebnis")
        body = json.loads(self.mock.calls[-1][1])
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertEqual(body["model"], "test")
        wav = self.call("tts", {"text":step["question"]})
        self.assertTrue(wav.startswith(b"RIFF"))
        self.assertEqual(json.loads(self.mock.calls[-1][1]), {"text":step["question"],"speed":0.95})

    def test_failures_and_no_redirects(self):
        for value in ["Fehler","Umleitung"]:
            n = len(self.mock.calls)
            self.call("turn", {"action":"answer","text":value}, 502)
            self.assertEqual(len(self.mock.calls), n+1)

    def test_origin_guard(self):
        self.call("turn", {"action":"skip"}, 403, Origin="http://example.org")
        self.call("turn", {"action":"skip"}, 403, Host="example.org")

    def test_manual_without_services(self):
        n = len(self.mock.calls)
        step = self.call("turn", {"action":"edit","field":"kunde","value":"Nord AG"})
        self.assertEqual(step["values"], {"kunde":"Nord AG"})
        self.call("export", {"values":step["values"],"format":"json"}, 400)
        self.assertEqual(n, len(self.mock.calls))
