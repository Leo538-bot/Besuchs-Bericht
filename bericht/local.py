"""Direktverbindung zu expliziten lokalen IPs. Keine Proxys, DNS-Namen oder Redirects."""
import http.client
import ipaddress
import json
import os
from urllib.parse import urlsplit
from .dialog import ROOT, ServiceError

ALLOWED = tuple(map(ipaddress.ip_network, ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12",
                                             "192.168.0.0/16", "::1/128", "fc00::/7"]))


def endpoint(url):
    error = ValueError("Nur localhost oder eine IP im privaten Netz ist erlaubt.")
    if not isinstance(url, str) or any(c.isspace() for c in url):
        raise error
    u = urlsplit(url)
    if (u.scheme not in ("http", "https") or not u.hostname or u.username is not None
            or u.query or u.fragment or "%" in u.hostname or u.port == 0):
        raise error
    ip = ipaddress.ip_address("127.0.0.1" if u.hostname == "localhost" else u.hostname)
    if not any(ip in net for net in ALLOWED):
        raise error
    return u.scheme, str(ip), u.port, u.path.rstrip("/")


def read_config(env=None):
    env = os.environ if env is None else env
    path = ROOT / "config.local.json"
    cfg = json.loads((path if path.exists() else ROOT / "config.json").read_text(encoding="utf-8-sig"))
    for name in ("llm", "stt", "tts"):
        override = env.get(name.upper() + "_BASE_URL", "").strip()
        if override.lower() == "off" and name != "llm":
            cfg[name] = None
        elif override:
            cfg[name] = {**(cfg[name] or {}), "base_url": override}
        item = cfg[name]
        if item is None and name != "llm":
            continue
        if name == "llm" and env.get("LLM_MODEL"):
            item["model"] = env["LLM_MODEL"].strip()
        if name == "tts" and env.get("TTS_SPEED"):
            item["speed"] = float(env["TTS_SPEED"])
        endpoint(item["base_url"])
        if name == "llm" and (not isinstance(item["model"], str) or not item["model"].strip()):
            raise ValueError(f"{name}: Modellname fehlt.")
        if name == "tts" and not 0 < item.get("speed", 1) <= 2:
            raise ValueError("tts: speed muss größer als 0 und höchstens 2 sein.")
    return cfg


def request(cfg, suffix, payload, mime, label, limit=256_000):
    scheme, host, port, path = endpoint(cfg["base_url"])
    client = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
    conn = client(host, port, timeout=100)
    try:
        conn.request("POST", path + suffix, body=payload, headers={"Content-Type": mime})
        r = conn.getresponse()
        if r.status != 200:
            raise ServiceError(f"{label}: HTTP {r.status}. Adresse, Modell und API-Format prüfen.")
        data = r.read(limit + 1)
        if not data or len(data) > limit:
            raise ServiceError(f"{label}: Leere oder zu große Antwort.")
        return data, r.getheader("Content-Type", "").split(";")[0].strip().lower()
    except (OSError, http.client.HTTPException):
        raise ServiceError(f"{label} nicht erreichbar. Läuft der lokale Dienst? Dienstadresse und Port prüfen.") from None
    finally:
        conn.close()


def encode(data):
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def parse(raw, label):
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):
        raise ServiceError(f"{label}: Ungültige JSON-Antwort.") from None


def post_json(cfg, suffix, body, label):
    raw, _ = request(cfg, suffix, encode(body), "application/json", label)
    return parse(raw, label)
