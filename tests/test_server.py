"""End-to-end checks using an independent OpenSSL client and temporary keys."""

import http.client
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAUNCH = [sys.executable, str(ROOT / "start.py"), "--host", "127.0.0.1", "--port", "0"]
REQUEST = b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"


class ServerTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.env = dict(os.environ, HOME=home.name, USERPROFILE=home.name)
        self.env.pop("OPENSSL_CONF", None)
        self.identity = Path(home.name) / ".deepsigma" / "tls" / "localhost"
        self.cert = self.identity / "server.crt"
        self.key = self.identity / "server.key"

    @contextmanager
    def serve(self, *args):
        with subprocess.Popen([*LAUNCH, *args], env=self.env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True) as proc:
            try:
                lines = []
                for line in proc.stdout:
                    lines.append(line)
                    if line.startswith("Listening on "):
                        yield int(line.rsplit(":", 1)[1])
                        return
                self.fail("Startup failed\n" + "".join(lines))
            finally:
                if proc.poll() is None:
                    proc.terminate()

    def reject_start(self, *args):
        result = subprocess.run([*LAUNCH, *args], env=self.env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn(b"Listening on", result.stdout)

    def connect(self, port, *options):
        cmd = ["openssl", "s_client", "-brief", "-connect", f"127.0.0.1:{port}",
               "-servername", "localhost", "-CAfile", str(self.cert),
               "-verify_hostname", "localhost", "-verify_return_error", "-ign_eof", *options]
        return subprocess.run(cmd, env=self.env, input=REQUEST, capture_output=True, timeout=10)

    def test_http_default(self):
        with self.serve() as port:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            self.addCleanup(conn.close)
            conn.request("GET", "/standalone.html")
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            page = response.read()
            self.assertIn(b'<section id="summary"', page)
            self.assertIn(b'<section id="checkout"', page)
            self.assertNotIn(b'<script src=', page)
            conn.request("HEAD", "/pq_tls.py")
            self.assertEqual(conn.getresponse().status, 404)
        self.assertFalse(self.identity.exists())

    def test_http_rejects_tls_before_a_newline(self):
        with self.serve("--diagnose") as port:
            with socket.create_connection(("127.0.0.1", port), timeout=3) as sock:
                sock.sendall(b"\x16\x03\x01\x02\x00")
                self.assertEqual(sock.recv(1), b"")
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            self.addCleanup(conn.close)
            conn.request("GET", "/health")
            self.assertEqual(conn.getresponse().read(), b"DeepSigma OK\n")

    def test_http_mobile_page(self):
        with self.serve() as port:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            self.addCleanup(conn.close)
            conn.request("GET", "/health")
            health = conn.getresponse()
            self.assertEqual(health.status, 200)
            self.assertEqual(health.read(), b"DeepSigma OK\n")
            conn.request("GET", "/?check=1")
            resp = conn.getresponse()
            self.assertEqual(resp.status, 200)
            html = resp.read()
            self.assertIsNone(resp.getheader("Location"))
            self.assertEqual(len(html), int(resp.getheader("Content-Length")))
            self.assertLess(len(html), 200_000)
            conn.request("GET", "/index.html")
            self.assertTrue(conn.getresponse().read() == html)
            self.assertIn(b"<h1>DeepSigma</h1>", html[:40000])
            self.assertIn(b"img-src 'self'", html)
            self.assertIn(b"font-src 'self'", html)
            self.assertIn(b'loading="lazy"', html)
            self.assertEqual(html, (ROOT / "index.html").read_bytes())
            for path in ("/assets/start.py", "/tests/test_server.py", "/.git/config",
                         "/pages/../start.py", "/README.md", "/build.py"):
                conn.request("HEAD", path)
                response = conn.getresponse()
                self.assertEqual(response.status, 404, path)
                response.read()

    def test_old_page_urls_land_on_their_sections(self):
        with self.serve() as port:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            self.addCleanup(conn.close)
            for path in (ROOT / "pages").glob("*.html"):
                for method in ("GET", "HEAD"):
                    with self.subTest(page=path.name, method=method):
                        conn.request(method, "/pages/" + path.name + "?old=1")
                        response = conn.getresponse()
                        self.assertEqual(response.status, 302)
                        self.assertEqual(response.getheader("Location"), "../index.html#" + path.stem)
                        self.assertEqual(response.read(), b"")
            for path in ("/template.html", "/pages/missing.html"):
                conn.request("HEAD", path)
                self.assertEqual(conn.getresponse().status, 404)

    def test_serves_all_assets(self):
        types = {".css": "text/css", ".js": "text/javascript",
                 ".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml",
                 ".woff": "font/woff", ".txt": "text/plain"}
        with self.serve() as port:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            self.addCleanup(conn.close)
            for path in ROOT.glob("assets/*/*"):
                if path.suffix not in types:
                    continue
                url = "/" + path.relative_to(ROOT).as_posix()
                with self.subTest(url=url):
                    conn.request("GET", url)
                    response = conn.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.headers.get_content_type(), types[path.suffix])
                    self.assertTrue(response.read() == path.read_bytes())

    def test_pq_and_certificate_reuse(self):
        with self.serve("--pq") as port:
            result = self.connect(port, "-tls1_3", "-groups", "X25519MLKEM768",
                                  "-sigalgs", "mldsa87")
            self.assertEqual(result.returncode, 0, result.stderr)
            for expected in (b"TLSv1.3", b"X25519MLKEM768", b"mldsa87", b"Verification: OK"):
                self.assertIn(expected, result.stderr)
            headers, _, body = result.stdout.partition(b"\r\n\r\n")
            self.assertIn(b"200 OK", headers[:100])
            self.assertEqual(len(body), int(re.search(rb"Content-Length: (\d+)", headers)[1]))
            self.assertIn(b"<h1>DeepSigma</h1>", body)
            self.assertLess(len(body), 200_000)
            certificate = self.cert.read_bytes()
            if os.name == "posix":
                self.assertEqual(self.key.stat().st_mode & 0o077, 0)
        with self.serve("--pq"):
            self.assertTrue(certificate == self.cert.read_bytes())
        with self.serve("--pq", "--cert", self.cert, "--key", self.key) as port:
            self.assertEqual(self.connect(port).returncode, 0)
        self.reject_start("--pq", "--name", "wrong.example", "--cert", self.cert, "--key", self.key)

    def test_no_fallback(self):
        with self.serve("--pq") as port:
            for options in (("-tls1_3", "-groups", "X25519", "-sigalgs", "mldsa87"),
                            ("-tls1_3", "-groups", "X25519MLKEM768", "-sigalgs", "mldsa65"),
                            ("-tls1_2",)):
                with self.subTest(options=options):
                    result = self.connect(port, *options)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn(b"HTTP/", result.stdout[:100])
            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                sock.sendall(REQUEST)
                try:
                    self.assertNotIn(b"HTTP/", sock.recv(100))
                except ConnectionResetError:
                    pass
            self.assertEqual(self.connect(port).returncode, 0)

    def test_invalid_options(self):
        self.reject_start("--pq", "--diagnose")
        self.reject_start("--name", "localhost")
        self.reject_start("--pq", "--cert", self.cert)
        self.reject_start("--pq", "--name", "0.0.0.0")
        self.reject_start("--pq", "--name", "../example")

    def test_reject_another_signing_key_type(self):
        self.identity.mkdir(parents=True)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ML-DSA-65", "-noenc",
                        "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost",
                        "-keyout", str(self.key), "-out", str(self.cert)],
                       env=self.env, check=True, capture_output=True, timeout=10)
        self.reject_start("--pq", "--cert", self.cert, "--key", self.key)


if __name__ == "__main__":
    unittest.main()
