#!/usr/bin/env python3
# ChaiBazaar - STEP 1: the smallest possible site, pure Python stdlib.
# Run:  python3 server.py   then open  http://127.0.0.1:8080
# NOTE: later steps add the deliberate weaknesses. This step is just the shell.
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os

HOST = os.environ.get("CHAI_HOST", "127.0.0.1")   # localhost only
PORT = int(os.environ.get("CHAI_PORT", "8080"))

PAGE = """<!doctype html><meta charset=utf-8><title>ChaiBazaar</title>
<style>body{font-family:system-ui;background:#0b1020;color:#eaf1ff;text-align:center;padding:60px}
a{color:#ffd166;margin:0 10px}</style>
<h1>&#9749; ChaiBazaar</h1><p>Garam chai, seedhe ghar.</p>
<nav><a href="/">Home</a><a href="/shop">Shop</a><a href="/team">Team</a></nav>"""

class Chai(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE.encode())
    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"ChaiBazaar step-1 running on http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Chai).serve_forever()
