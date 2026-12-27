"""Hackmas Fly Watcher - personal agent running inside a Fly.io Sprite.

It discovers its Sprites connector through the in-Sprite gateway
(http://sprite.internal/v1/gateway/list) and calls the Fly.io Machines
API through that connector, so the real API token never enters the Sprite.
"""
import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

ORG = os.environ.get("FLY_ORG", "fitri-febrianti")
GATEWAY = "http://sprite.internal/v1/gateway"
JAKARTA = timezone(timedelta(hours=7))


def get_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode() or "{}")


def find_connector(node):
    if isinstance(node, dict):
        blob = json.dumps(node)
        if node.get("gateway_base_url") and node.get("connection_id") and "api.machines.dev" in blob:
            return node
        for value in node.values():
            found = find_connector(value)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = find_connector(value)
            if found:
                return found
    return None


def fly_apps_via_connector():
    """Call GET /v1/apps through the Fly.io Machines Sprites connector."""
    _, listing = get_json(GATEWAY + "/list")
    chosen = find_connector(listing)
    if chosen is None:
        return {"error": "Fly.io Machines connector not found", "gateway_keys": list(listing) if isinstance(listing, dict) else type(listing).__name__}
    base = chosen["gateway_base_url"].rstrip("/")
    status, data = get_json(base + "/v1/apps?org_slug=" + ORG)
    return {"provider": "Fly.io Machines (Sprites connector)", "status": status, "data": data}


def brief():
    now = datetime.now(JAKARTA)
    try:
        result = fly_apps_via_connector()
    except Exception as exc:
        result = {"error": str(exc)}
    apps = []
    data = result.get("data") or {}
    if isinstance(data, dict):
        apps = data.get("apps") or data.get("data") or []
    return now, result, apps


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self.send_json({"ok": True})
        now, result, apps = brief()
        if path == "/api/brief":
            return self.send_json({"agent": "Hackmas Fly Watcher", "time_jakarta": now.isoformat(), "org": ORG, "connector_result": result, "app_count": len(apps) if isinstance(apps, list) else None})
        names = "".join("<li>%s</li>" % html.escape(str(a.get("name", a))) for a in apps if isinstance(a, dict))
        if not names:
            names = "<li>Belum ada aplikasi Fly.io di organisasi ini - Sprite ini adalah proyek pertamamu.</li>"
        page = """<!doctype html><html lang="id"><head><meta charset="utf-8"><title>Hackmas Fly Watcher</title><style>body{font-family:system-ui;max-width:720px;margin:40px auto;padding:0 20px;line-height:1.6}code{background:#eee;padding:2px 6px;border-radius:4px}.card{border:1px solid #ddd;border-radius:12px;padding:20px}</style></head><body><h1>Hackmas Fly Watcher</h1><p>Halo Fitri! Aku personal agent yang berjalan di dalam <b>Sprite Fly.io</b>.</p><div class="card"><p>Waktu Jakarta: <b>{time}</b></p><p>Konektor Sprites: <code>{provider}</code> (status HTTP {status}) - token API tidak pernah masuk ke Sprite.</p><p>Aplikasi di organisasi <code>{org}</code>:</p><ul>{names}</ul></div><p>Lihat data mentah agent di <a href="/api/brief">/api/brief</a>. Dibangun untuk Hack-mas 2026.</p></body></html>""".format(time=html.escape(now.strftime("%A, %d %B %Y %H:%M WIB")), provider=html.escape(str(result.get("provider", "Fly.io Machines"))), status=html.escape(str(result.get("status", result.get("error", "-")))), org=html.escape(ORG), names=names)
        body = page.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, obj):
        body = json.dumps(obj, indent=2, default=str).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print("Hackmas Fly Watcher listening on", port, flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
