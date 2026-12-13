import http.client
import json
import threading
import unittest

from app import create_server
from bericht.local import read_config


class DockerTests(unittest.TestCase):
    def test_compose_overrides(self):
        cfg = read_config({"LLM_BASE_URL": "http://192.168.3.4:8080/v1",
                           "LLM_MODEL": "qwen3-8b", "STT_BASE_URL": "off",
                           "TTS_SPEED": "0.95", "TTS_BASE_URL": "http://127.0.0.1:8000"})
        self.assertEqual(cfg["llm"], {"base_url":"http://192.168.3.4:8080/v1", "model":"qwen3-8b"})
        self.assertIsNone(cfg["stt"])
        self.assertEqual(cfg["tts"]["speed"], 0.95)

    def test_environment_cannot_enable_cloud(self):
        for key in ["LLM_BASE_URL", "TTS_BASE_URL", "STT_BASE_URL"]:
            with self.assertRaises(ValueError):
                read_config({key:"https://example.com/v1"})

    def test_tls_proxy_validation(self):
        for origin in ["http://internal.test", "https://foo.test/", "https://user:pw@internal.test", "*"]:
            with self.assertRaises(ValueError):
                create_server(read_config({}), https_origin=origin)

    def test_health_and_origin(self):
        srv = create_server(read_config({}), https_origin="https://bericht.test")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self.assertEqual(srv.server_address[0], "127.0.0.1")
            for host, origin, expected in [
                    (srv.authority, "http://" + srv.authority, 200),
                    ("bericht.test", "https://bericht.test", 200),
                    ("bericht.test", "http://bericht.test", 403),
                    ("fremd.test", "https://fremd.test", 403)]:
                client = http.client.HTTPConnection(srv.authority,timeout=3)
                client.request("GET","/health",headers={"Host":host,"Origin":origin})
                response = client.getresponse()
                self.assertEqual(response.status, expected)
                if expected == 200:
                    self.assertEqual(json.loads(response.read()), {"status":"ok"})
                client.close()
        finally:
            srv.shutdown()
            srv.server_close()
