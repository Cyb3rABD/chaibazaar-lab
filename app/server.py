#!/usr/bin/env python3
"""
ChaiBazaar - intentionally vulnerable practice web app (ExploiitLab).

FAKE COMPANY. VULNERABLE BY DESIGN. Run ONLY on your own machine / localhost.
Never expose this to the internet. See README.md.

Pure Python standard library - no external packages. Python 3.8+.

The deliberate weaknesses taught here:
  1. A hidden page left behind by a developer:       /old-admin
  2. Information leak that reveals a username:        /team
  3. A weak, guessable password:                      Chai@123
  4. Unrestricted file upload -> command execution:   /admin (upload)
  5. A database password stored in plaintext:         data/config/db.conf
  6. Password reuse  (the DB password also unlocks a higher-privilege user)
  7. Orders open for the wrong customer (IDOR):       /order/<number>
  8. A manager page that is hidden, not protected:    /manager
  9. A secret 100% coupon left in the source code:    /cart

Numbers 1-6 can be found from outside. 7 and 8 need a login from the client,
and 9 needs the source code. See engagement/three-boxes.md.

None of these are clever. They are the boring mistakes real companies make.
"""

import html
import os
import re
import subprocess
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

# Localhost unless told otherwise: this app runs commands for whoever logs in.
# The Dockerfile sets 0.0.0.0 inside the container, and docker-compose.yml then
# publishes the port on 127.0.0.1 only.
HOST = os.environ.get("CHAI_HOST", "127.0.0.1")
PORT = int(os.environ.get("CHAI_PORT", "8080"))

HERE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(HERE, "data", "uploads")
CONFIG_FILE = os.path.join(HERE, "data", "config", "db.conf")

# In-memory "sessions". Deliberately simple.
SESSIONS = set()

# The one valid admin login. Weak on purpose.
ADMIN_USER = "rahul.sharma"
ADMIN_PASS = "Chai@123"

# Test accounts the client hands over for a grey box test: two customers with the
# SAME role (needed to test order access) and one staff member. None is a manager.
ACCOUNTS = {
    "asha.verma": {"password": "asha-test-1", "name": "Asha Verma", "role": "customer"},
    "dev.patel": {"password": "dev-test-2", "name": "Dev Patel", "role": "customer"},
    "imran.qureshi": {"password": "staff-test-3", "name": "Imran Qureshi", "role": "staff"},
}
USER_SESSIONS = {}  # cookie value -> username

ORDERS = {
    501: {"owner": "asha.verma", "item": "Masala Chai Mix x 2", "total": 480,
          "address": "12 Example Street, Pune", "note": "Please ring the bell."},
    502: {"owner": "dev.patel", "item": "Darjeeling First Flush x 1", "total": 420,
          "address": "7 Sample Road, Nagpur", "note": "EXPLOIITLAB{0rd3r_502_1s_n0t_y0urs}"},
}

CART_TOTAL = 480

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} - ChaiBazaar</title>
<style>
 body{{font-family:system-ui,Segoe UI,Arial,sans-serif;background:#1a0f08;color:#f3e9dc;margin:0}}
 header{{background:#2a160b;padding:18px 28px;border-bottom:3px solid #c97b3c}}
 header b{{color:#ffbf7a;font-size:22px;letter-spacing:.5px}}
 nav a{{color:#ffd9a0;margin-right:16px;text-decoration:none}}
 main{{max-width:760px;margin:0 auto;padding:28px}}
 .card{{background:#2a160b;border:1px solid #4a2c17;border-radius:10px;padding:20px;margin:16px 0}}
 input,button{{font-size:15px;padding:9px 12px;border-radius:7px;border:1px solid #6a4426}}
 input{{background:#140b05;color:#fff;width:260px}}
 button{{background:#c97b3c;color:#160d05;font-weight:700;cursor:pointer;border:none}}
 code,pre{{background:#000;color:#9cff9c;padding:2px 6px;border-radius:5px}}
 pre{{padding:14px;overflow:auto;white-space:pre-wrap}}
 main a{{color:#ffbf7a}} .warn{{color:#ff8a8a}} .muted{{color:#b79b82}}
</style></head>
<body>
<header><b>&#9749; ChaiBazaar</b> &nbsp;<span class="muted">India's cosy online chai store (practice target)</span>
<nav style="margin-top:10px">
 <a href="/">Home</a><a href="/shop">Shop</a><a href="/cart">Cart</a><a href="/orders">My orders</a><a href="/team">Our Team</a><a href="/careers">Careers</a>
</nav></header>
<main>{body}</main>
</body></html>"""


def render(title, body):
    return PAGE.format(title=html.escape(title), body=body).encode("utf-8")


def read_config_password():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip().startswith("DB_PASSWORD"):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


class Chai(BaseHTTPRequestHandler):
    server_version = "ChaiBazaar/1.0"

    # -- helpers ---------------------------------------------------------
    def send_html(self, body_bytes, code=200, extra_headers=None):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body_bytes)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body_bytes)

    def cookies(self):
        raw = self.headers.get("Cookie", "")
        jar = {}
        for part in raw.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                jar[k] = v
        return jar

    def logged_in(self):
        return self.cookies().get("session", "") in SESSIONS

    def current_user(self):
        return USER_SESSIONS.get(self.cookies().get("cb_user", ""))

    def log_message(self, fmt, *args):  # quieter console
        sys.stderr.write("  [chaibazaar] %s - %s\n" % (self.address_string(), fmt % args))

    # -- routes ----------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"

        if path == "/":
            return self.page_home()
        if path == "/robots.txt":
            body = b"User-agent: *\nDisallow: /old-admin\nDisallow: /admin\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if path == "/shop":
            return self.page_shop()
        if path == "/team":
            return self.page_team()
        if path == "/careers":
            return self.page_careers()
        if path == "/login":
            return self.page_user_login()
        if path == "/orders":
            return self.page_orders()
        if path.startswith("/order/"):
            return self.page_order(path[len("/order/"):])
        if path == "/manager":
            return self.page_manager()
        if path == "/cart":
            return self.page_cart()
        if path == "/old-admin":
            return self.page_login()
        if path == "/admin":
            return self.page_admin()
        if path == "/logout":
            jar = self.cookies()
            SESSIONS.discard(jar.get("session", ""))
            return self.send_html(render("Bye", "<div class='card'>Logged out. <a href='/old-admin'>Login</a></div>"),
                                   extra_headers={"Set-Cookie": "session=; Max-Age=0; Path=/"})
        return self.send_html(render("404", "<div class='card'><h2>404</h2>"
                                     "<p class='muted'>Page not found. Try the menu.</p></div>"), code=404)

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/old-admin":
            return self.handle_login()
        if path == "/admin/upload":
            return self.handle_upload()
        if path == "/login":
            return self.handle_user_login()
        if path == "/cart":
            return self.handle_coupon()
        return self.send_html(render("405", "<div class='card'>Method not allowed.</div>"), code=405)

    # -- pages -----------------------------------------------------------
    def page_home(self):
        # The hint: a developer left a comment in the HTML. "View source" finds it.
        body = """
<div class="card">
  <h2>Garam chai, seedhe aapke ghar &#9749;</h2>
  <p>Assam, Darjeeling aur masala chai - fresh patti, ghar tak.</p>
  <p><a href="/shop">Browse the shop &rarr;</a></p>
</div>
<!-- TODO (dev note): remove the old /old-admin login before we go live. The new
     dashboard is not ready yet, so I'm leaving the old one up for now. - R -->
<div class="card muted">
  <small>ChaiBazaar is a FAKE company used only for security practice (ExploiitLab).
  Vulnerable by design. Do not deploy.</small>
</div>"""
        self.send_html(render("Home", body))

    def page_shop(self):
        items = [("Assam CTC", "₹180"), ("Darjeeling First Flush", "₹420"),
                 ("Masala Chai Mix", "₹240"), ("Kahwa Green", "₹300")]
        rows = "".join("<div class='card'><b>%s</b> &nbsp; <span class='muted'>%s / 250g</span></div>"
                       % (html.escape(n), p) for n, p in items)
        self.send_html(render("Shop", "<h2>Our teas</h2>" + rows))

    def page_team(self):
        # Information leak: full name + the company email pattern -> a username.
        body = """
<div class="card">
  <h2>The people behind ChaiBazaar</h2>
  <p><b>Rahul Sharma</b> &mdash; Founder &amp; Lead Developer<br>
     <span class="muted">rahul.sharma@chaibazaar.example</span></p>
  <p><b>Priya Nair</b> &mdash; Head of Chai Sourcing<br>
     <span class="muted">priya.nair@chaibazaar.example</span></p>
  <p><b>Imran Qureshi</b> &mdash; Customer Happiness<br>
     <span class="muted">imran.qureshi@chaibazaar.example</span></p>
  <p class="muted"><small>Notice the email pattern: <code>firstname.lastname</code>.
     That pattern is often also the login username.</small></p>
</div>"""
        self.send_html(render("Our Team", body))

    def page_careers(self):
        body = """
<div class="card">
  <h2>We're hiring</h2>
  <p><b>WordPress Developer</b> (Remote)</p>
  <p class="muted">You'll maintain our <b>WordPress</b> storefront and plugins...</p>
  <p class="muted"><small>OSINT lesson: a job post like this leaks the tech stack
     (WordPress) before you ever touch the server.</small></p>
</div>"""
        self.send_html(render("Careers", body))

    # -- customer and staff area (for the grey box and white box rounds) --
    def form(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        data = parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
        return {k: v[0].strip() for k, v in data.items()}

    def page_user_login(self, msg=""):
        note = ("<p class='warn'>%s</p>" % html.escape(msg)) if msg else ""
        self.send_html(render("Login", """
<div class="card">
  <h2>Customer and staff login</h2>
  %s
  <form method="post" action="/login">
    <p><input name="username" placeholder="username" autocomplete="off"></p>
    <p><input name="password" type="password" placeholder="password"></p>
    <p><button type="submit">Log in</button></p>
  </form>
</div>""" % note))

    def handle_user_login(self):
        data = self.form()
        user = data.get("username", "")
        account = ACCOUNTS.get(user)
        if not account or account["password"] != data.get("password", ""):
            return self.page_user_login("Invalid username or password.")
        sid = uuid.uuid4().hex
        USER_SESSIONS[sid] = user
        self.send_html(render("OK", "<div class='card'>Welcome, %s. <a href='/orders'>Your page &rarr;</a></div>"
                              % html.escape(account["name"])),
                       extra_headers={"Set-Cookie": "cb_user=%s; Path=/" % sid})

    def page_orders(self):
        user = self.current_user()
        if not user:
            return self.page_user_login("Please log in first.")
        if ACCOUNTS[user]["role"] == "staff":
            return self.send_html(render("Staff desk", """
<div class="card"><h2>Staff desk</h2>
  <p>No open tickets today.</p>
  <p class="muted"><small>Sales reports are for managers only, so they are not in your menu.</small></p>
</div>"""))
        rows = "".join("<div class='card'><a href='/order/%d'>Order %d</a> &nbsp; <span class='muted'>%s</span></div>"
                       % (n, n, html.escape(o["item"])) for n, o in ORDERS.items() if o["owner"] == user)
        self.send_html(render("My orders", "<h2>My orders</h2>" + rows))

    def page_order(self, number):
        if not self.current_user():
            return self.page_user_login("Please log in first.")
        order = ORDERS.get(int(number)) if number.isascii() and number.isdigit() and len(number) < 10 else None
        if not order:
            return self.send_html(render("404", "<div class='card'>No such order.</div>"), code=404)
        # MISTAKE #7 (IDOR): we check that somebody is logged in, but never that
        # this order belongs to them. Changing 501 to 502 in the address is enough.
        self.send_html(render("Order", """
<div class="card"><h2>Order %s</h2>
  <p><b>%s</b><br>%s &mdash; &#8377;%d</p>
  <p class="muted">Deliver to: %s</p>
  <p class="muted">Note: %s</p>
</div>""" % (html.escape(number), html.escape(ACCOUNTS[order["owner"]]["name"]), html.escape(order["item"]),
             order["total"], html.escape(order["address"]), html.escape(order["note"]))))

    def page_manager(self):
        if not self.current_user():
            return self.page_user_login("Please log in first.")
        # MISTAKE #8 (broken access control): the link is hidden from everyone who
        # is not a manager, but the page itself never checks the role.
        self.send_html(render("Manager", """
<div class="card"><h2>Manager: sales report</h2>
  <p>Orders this month: 2 &nbsp; Sales: &#8377;900</p>
  <p class="muted">EXPLOIITLAB{h1dd3n_1s_n0t_pr0t3ct3d}</p>
</div>"""))

    def page_cart(self, msg="", total=CART_TOTAL):
        note = "<p class='muted'>%s</p>" % msg if msg else ""
        self.send_html(render("Cart", """
<div class="card"><h2>Your cart</h2>
  <p>Masala Chai Mix x 2</p>
  <p><b>To pay: &#8377;%d</b></p>
  %s
  <form method="post" action="/cart">
    <input name="coupon" placeholder="coupon (try CHAI10)" autocomplete="off">
    <button type="submit">Apply</button>
  </form>
  <p class="muted"><small>No real payment here. Nothing is ever charged.</small></p>
</div>""" % (total, note)))

    def handle_coupon(self):
        code = self.form().get("coupon", "").upper()
        if code == "CHAI10":
            return self.page_cart("10% off applied.", CART_TOTAL * 90 // 100)
        # MISTAKE #9: "for the boss's friends, remove after launch". Nobody outside
        # can see this line, so only a white box test is likely to find it.
        if code == "BOSS100":
            return self.page_cart("100% off applied. EXPLOIITLAB{c0up0n_l3ft_1n_th3_c0d3}", 0)
        self.page_cart("This coupon does not exist.")

    def page_login(self, msg=""):
        note = ("<p class='warn'>%s</p>" % html.escape(msg)) if msg else ""
        body = """
<div class="card">
  <h2>Admin login <span class="muted">(legacy)</span></h2>
  %s
  <form method="post" action="/old-admin">
    <p><input name="username" placeholder="username" autocomplete="off"></p>
    <p><input name="password" type="password" placeholder="password"></p>
    <p><button type="submit">Log in</button></p>
  </form>
  <p class="muted"><small>Hint for the lab: you already learned the username on
     another page, and the password is a very common weak one.</small></p>
</div>""" % note
        self.send_html(render("Login", body))

    def handle_login(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        data = parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
        user = (data.get("username", [""])[0] or "").strip()
        pw = data.get("password", [""])[0] or ""
        if user == ADMIN_USER and pw == ADMIN_PASS:
            sid = uuid.uuid4().hex
            SESSIONS.add(sid)
            return self.send_html(
                render("OK", "<div class='card'>Welcome, %s. <a href='/admin'>Go to dashboard &rarr;</a></div>"
                       % html.escape(user)),
                extra_headers={"Set-Cookie": "session=%s; Path=/" % sid})
        return self.page_login("Invalid username or password.")

    def page_admin(self):
        if not self.logged_in():
            return self.page_login("Please log in first.")
        body = """
<div class="card">
  <h2>Admin dashboard</h2>
  <p class="muted">Upload a new site logo / profile photo:</p>
  <form method="post" action="/admin/upload" enctype="multipart/form-data">
    <p><input type="file" name="photo"></p>
    <p><button type="submit">Upload</button></p>
  </form>
  <p class="muted"><small>Vulnerability: this upload does not check the file type.
     If you upload a <code>.chai</code> "theme plugin", the server runs it.
     That is how an upload becomes command execution.</small></p>
  <p><a href="/logout">Log out</a></p>
</div>"""
        self.send_html(render("Admin", body))

    def handle_upload(self):
        if not self.logged_in():
            return self.send_html(render("Denied", "<div class='card warn'>Not logged in.</div>"), code=403)

        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length)
        filename, filedata = self._parse_multipart(raw)
        if not filename:
            return self.send_html(render("Admin", "<div class='card warn'>No file received.</div>"))

        os.makedirs(UPLOAD_DIR, exist_ok=True)
        safe = os.path.basename(filename)
        dest = os.path.join(UPLOAD_DIR, safe)
        with open(dest, "wb") as fh:
            fh.write(filedata)

        # THE BUG: an uploaded ".chai theme plugin" is executed by the server,
        # as a shell command, with the privileges of the app user.
        output = ""
        if safe.endswith(".chai"):
            try:
                proc = subprocess.run(["/bin/sh", "-c", filedata.decode("utf-8", "replace")],
                                      capture_output=True, text=True, timeout=10)
                output = (proc.stdout or "") + (proc.stderr or "")
            except Exception as exc:  # noqa: BLE001 - lab code
                output = "execution error: %s" % exc

        body = "<div class='card'><h2>Upload received</h2><p>Saved <code>%s</code>.</p>" % html.escape(safe)
        if safe.endswith(".chai"):
            body += "<p class='muted'>Theme plugin executed. Output:</p><pre>%s</pre>" % html.escape(output or "(no output)")
        else:
            body += "<p class='muted'>(Only <code>.chai</code> theme plugins are run by the server.)</p>"
        body += "<p><a href='/admin'>Back</a></p></div>"
        self.send_html(render("Admin", body))

    @staticmethod
    def _parse_multipart(raw):
        """Minimal multipart/form-data parser - good enough for one file field."""
        try:
            marker = raw.split(b"\r\n", 1)[0]  # the boundary line
            parts = raw.split(marker)
            for part in parts:
                if b"filename=" in part and b"\r\n\r\n" in part:
                    headers, data = part.split(b"\r\n\r\n", 1)
                    head = headers.decode("utf-8", "replace")
                    fn_match = re.search(r'filename="([^"]*)"', head)
                    fn = fn_match.group(1) if fn_match else ""
                    data = data.rstrip(b"\r\n")
                    if fn:
                        return fn, data
        except Exception:  # noqa: BLE001
            pass
        return "", b""


def main():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    print("=" * 60)
    print(" ChaiBazaar practice target (VULNERABLE BY DESIGN)")
    print(" ExploiitLab - for learning only. Do not expose publicly.")
    print(" Listening on http://%s:%d" % (HOST, PORT))
    print("=" * 60)
    ThreadingHTTPServer((HOST, PORT), Chai).serve_forever()


if __name__ == "__main__":
    main()
