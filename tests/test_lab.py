"""Checks that every deliberate weakness still works, and that the lab stays on localhost.

Run from the repo folder:  python -m unittest discover -s tests
"""
import http.client
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.parse import urlencode

os.environ.pop("CHAI_HOST", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import server  # noqa: E402


class LabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        server.UPLOAD_DIR = cls.tmp.name
        server.Chai.log_message = lambda *a: None
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Chai)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def ask(self, path, data=None, cookie="", ctype="application/x-www-form-urlencoded"):
        con = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=10)
        body = urlencode(data) if isinstance(data, dict) else data
        con.request("POST" if body is not None else "GET", path, body,
                    {"Cookie": cookie, "Content-Type": ctype})
        res = con.getresponse()
        text = res.read().decode("utf-8")
        con.close()
        return res.status, text, (res.getheader("Set-Cookie") or "").split(";")[0]

    def login(self, user, password, path="/login"):
        return self.ask(path, {"username": user, "password": password})[2]

    def test_listens_on_localhost_by_default(self):
        self.assertEqual(server.HOST, "127.0.0.1")

    def test_public_pages(self):
        for path in ("/", "/shop", "/cart", "/team", "/careers", "/old-admin", "/login"):
            self.assertEqual(self.ask(path)[0], 200, path)
        self.assertEqual(self.ask("/nothing")[0], 404)

    def test_black_box_recon_and_weak_login(self):
        self.assertIn("/old-admin", self.ask("/")[1])
        self.assertIn("rahul.sharma", self.ask("/team")[1])
        self.assertEqual(self.login("rahul.sharma", "wrong", "/old-admin"), "")
        cookie = self.login("rahul.sharma", "Chai@123", "/old-admin")
        self.assertIn("upload", self.ask("/admin", cookie=cookie)[1].lower())

    def upload(self, name, content, cookie=""):
        body = ('--b\r\nContent-Disposition: form-data; name="photo"; filename="%s"\r\n\r\n%s\r\n--b--\r\n'
                % (name, content)).encode()
        return self.ask("/admin/upload", body, cookie, "multipart/form-data; boundary=b")

    def test_upload_needs_login(self):
        self.assertEqual(self.upload("x.chai", "echo hi")[0], 403)

    @unittest.skipUnless(os.path.exists("/bin/sh"), "needs Linux or macOS")
    def test_upload_runs_commands(self):
        cookie = self.login("rahul.sharma", "Chai@123", "/old-admin")
        self.assertIn("lab-42", self.upload("x.chai", "echo lab-$((40+2))", cookie)[1])

    def test_orders_need_login(self):
        self.assertNotIn("EXPLOIITLAB{", self.ask("/order/502")[1])
        self.assertNotIn("EXPLOIITLAB{", self.ask("/manager")[1])

    def test_grey_box_idor(self):
        cookie = self.login("asha.verma", "asha-test-1")
        mine = self.ask("/orders", cookie=cookie)[1]
        self.assertIn("/order/501", mine)
        self.assertNotIn("/order/502", mine)
        self.assertIn("0rd3r_502", self.ask("/order/502", cookie=cookie)[1])
        for bad in ("999", "abc", "-1", "9" * 5000):
            self.assertEqual(self.ask("/order/" + bad, cookie=cookie)[0], 404, bad[:10])

    def test_grey_box_hidden_manager_page(self):
        cookie = self.login("imran.qureshi", "staff-test-3")
        self.assertNotIn("/manager", self.ask("/orders", cookie=cookie)[1])
        self.assertIn("h1dd3n", self.ask("/manager", cookie=cookie)[1])

    def test_white_box_coupon(self):
        self.assertIn("432", self.ask("/cart", {"coupon": "CHAI10"})[1])
        self.assertIn("c0up0n", self.ask("/cart", {"coupon": "boss100"})[1])
        self.assertIn("does not exist", self.ask("/cart", {"coupon": "<b>x"})[1])
        for path in ("/", "/shop", "/cart"):
            self.assertNotIn("BOSS100", self.ask(path)[1])


if __name__ == "__main__":
    unittest.main()
