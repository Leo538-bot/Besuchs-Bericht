"""Einzelplatz-App; kein globaler Berichtszustand, kein Schreiben von Mitschriften."""
import argparse
import json
import os
from urllib.parse import urlsplit
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from bericht.dialog import ROOT, SPEC, Invalid, ServiceError, result, turn
from bericht.export import export_file, EXPORTERS
from bericht.llama import Llama
from bericht.local import encode, read_config
from bericht.speech import transcribe, synthesize

STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/theme.js": ("theme.js", "text/javascript; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, mime, body, filename=None):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; media-src 'self' blob:; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def json(self, data, status=200):
        self.send(status, "application/json; charset=utf-8", encode(data))

    def local(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        expected = self.server.origins.get(host)
        if not expected or (origin is not None and origin != expected):
            self.json({"error": "Nur lokaler Zugriff erlaubt."}, 403)
            return False
        return True

    def do_GET(self):
        if not self.local():
            return
        if self.path == "/health":
            return self.json({"status": "ok"})
        if self.path in STATIC:
            name, mime = STATIC[self.path]
            return self.send(200, mime, (ROOT / "web" / name).read_bytes())
        if self.path == "/api/start":
            cfg = self.server.cfg
            return self.json(dict(spec=SPEC, state=result({}, []), llm=cfg["llm"],
                                  stt=(cfg["stt"] or {}).get("base_url"), tts=(cfg["tts"] or {}).get("base_url"),
                                  formats={k: v[0] for k, v in EXPORTERS.items()}))
        self.json({"error": "Nicht gefunden."}, 404)

    def do_POST(self):
        if not self.local():
            return
        try:
            self.post()
        except Invalid as exc:
            self.json({"error": str(exc)}, 400)
        except ServiceError as exc:
            self.json({"error": str(exc)}, 502)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.json({"error": "Lokaler Fehler. Die bisherigen Eingaben bleiben erhalten."}, 500)

    def post(self):
        cfg = self.server.cfg
        length = self.headers.get("Content-Length", "")
        audio = self.path == "/api/stt"
        if not length.isdecimal() or len(length) > 8 or not 0 < int(length) <= (12_000_000 if audio else 512_000):
            raise Invalid("Anfrage leer oder zu groß.")
        self.connection.settimeout(30)
        raw = self.rfile.read(int(length))
        mime = self.headers.get_content_type()
        if audio:
            return self.json({"text": transcribe(cfg["stt"], raw, mime)})
        if mime != "application/json":
            raise Invalid("JSON erwartet.")
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            raise Invalid("Ungültiges JSON.") from None
        if not isinstance(data, dict):
            raise Invalid("Objekt erwartet.")
        if self.path == "/api/turn":
            return self.json(turn(data, self.server.extract))
        if self.path == "/api/tts":
            mime, raw = synthesize(cfg["tts"], data.get("text"))
            return self.send(200, mime, raw)
        if self.path == "/api/export":
            fmt = data.get("format")
            mime, raw = export_file(data.get("values"), fmt)
            return self.send(200, mime, raw, f"Besuchsbericht.{fmt}")
        self.json({"error": "Nicht gefunden."}, 404)


def create_server(cfg, port=0, https_origin=""):
    if https_origin:
        u = urlsplit(https_origin)
        if (u.scheme != "https" or not u.hostname or u.username is not None or not u.port and ":" in u.netloc
                or https_origin != "https://" + u.netloc or any(c.isspace() for c in u.netloc)):
            raise ValueError("REPORT_HTTPS_ORIGIN: https://name ohne Pfad oder abschließenden Schrägstrich erwartet.")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.cfg = cfg
    server.authority = f"127.0.0.1:{server.server_port}"
    server.origins = {host: "http://" + host for host in
                      (server.authority, f"localhost:{server.server_port}")}
    if https_origin:
        server.origins[u.netloc] = https_origin
    server.extract = Llama(cfg["llm"])
    return server


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--port", type=int, default=os.environ.get("REPORT_PORT", "8765"))
    cli.add_argument("--no-browser", action="store_true")
    args = cli.parse_args()
    try:
        server = create_server(read_config(), args.port, os.environ.get("REPORT_HTTPS_ORIGIN", "").strip())
    except (ValueError, TypeError, KeyError, OSError) as exc:
        raise SystemExit(f"Start fehlgeschlagen: {exc}") from None
    url = "http://" + server.authority + "/"
    print(f"Besuchsbericht: {url}   |   Beenden: Strg+C", flush=True)
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=[url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
