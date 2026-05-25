#!/usr/bin/env python3
"""植物浇水提醒 - 本地 Web 服务 (Python 标准库 + SQLite)"""

import os
import sqlite3
import json
import mimetypes
import urllib.parse
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "plants.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cycle_days INTEGER NOT NULL,
            last_watered TEXT NOT NULL,
            notes TEXT DEFAULT ''
        )
        """
    )
    conn.commit()
    conn.close()


def plant_to_dict(row):
    d = dict(row)
    last = datetime.strptime(d["last_watered"], "%Y-%m-%d").date()
    today = date.today()
    days_since = (today - last).days
    cycle = d["cycle_days"]
    next_in = cycle - days_since
    d["days_since_watered"] = days_since
    d["days_until_next"] = next_in
    d["needs_water"] = days_since >= cycle
    return d


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, rel_path):
        if rel_path == "":
            rel_path = "index.html"
        path = os.path.normpath(os.path.join(STATIC_DIR, rel_path))
        if not path.startswith(STATIC_DIR):
            self.send_error(403, "Forbidden")
            return
        if not os.path.isfile(path):
            self.send_error(404, "Not Found")
            return
        with open(path, "rb") as f:
            data = f.read()
        ctype, _ = mimetypes.guess_type(path)
        if ctype is None:
            ctype = "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8" if ctype.startswith("text/") else ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/plants":
            conn = get_db()
            rows = conn.execute("SELECT * FROM plants ORDER BY id DESC").fetchall()
            conn.close()
            plants = [plant_to_dict(r) for r in rows]
            self._send_json(200, {"plants": plants})
            return

        if path == "/":
            self._send_static("")
            return
        rel = path.lstrip("/")
        if rel and os.path.isfile(os.path.join(STATIC_DIR, rel)):
            self._send_static(rel)
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/plants":
            try:
                data = self._read_json()
                name = (data.get("name") or "").strip()
                cycle_days = int(data.get("cycle_days"))
                last_watered = (data.get("last_watered") or date.today().isoformat()).strip()
                notes = (data.get("notes") or "").strip()
                if not name or cycle_days <= 0:
                    raise ValueError("参数不合法")
                datetime.strptime(last_watered, "%Y-%m-%d")
                conn = get_db()
                cur = conn.execute(
                    "INSERT INTO plants (name, cycle_days, last_watered, notes) VALUES (?, ?, ?, ?)",
                    (name, cycle_days, last_watered, notes),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM plants WHERE id = ?", (cur.lastrowid,)).fetchone()
                conn.close()
                self._send_json(201, {"plant": plant_to_dict(row)})
            except Exception as e:
                self._send_json(400, {"error": str(e)})
            return

        if path.startswith("/api/plants/") and path.endswith("/water"):
            try:
                pid = int(path.split("/")[-2])
                conn = get_db()
                conn.execute(
                    "UPDATE plants SET last_watered = ? WHERE id = ?",
                    (date.today().isoformat(), pid),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM plants WHERE id = ?", (pid,)).fetchone()
                conn.close()
                if not row:
                    self._send_json(404, {"error": "not found"})
                    return
                self._send_json(200, {"plant": plant_to_dict(row)})
            except Exception as e:
                self._send_json(400, {"error": str(e)})
            return

        self.send_error(404, "Not Found")

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/plants/"):
            try:
                pid = int(path.split("/")[-1])
                conn = get_db()
                conn.execute("DELETE FROM plants WHERE id = ?", (pid,))
                conn.commit()
                conn.close()
                self._send_json(200, {"ok": True})
            except Exception as e:
                self._send_json(400, {"error": str(e)})
            return

        self.send_error(404, "Not Found")


def main():
    init_db()
    if not os.path.isdir(STATIC_DIR):
        os.makedirs(STATIC_DIR, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8080), Handler)
    print("🌱 植物浇水提醒 已启动: http://127.0.0.1:8080/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
