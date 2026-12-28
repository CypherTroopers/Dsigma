#!/usr/bin/env python3
"""Serve DeepSigma over HTTP or opt in to post-quantum TLS 1.3 with --pq."""

import argparse
import http.client
import os
import re
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from build import HTML, MIME, ROOT, public_file, read_source, render_page, section_ids, standalone


def resource(path):
    """Re-read source files so edits are visible on the next refresh."""
    if path == "/health":
        return "text/plain; charset=utf-8", b"DeepSigma OK\n"
    if path in ("/", "/index.html"):
        return HTML, render_page().encode("utf-8")
    if path == "/standalone.html":
        return HTML, standalone(render_page())
    file = public_file(path)
    if file is None:
        return None
    return MIME[file.suffix], file.read_bytes()


class PageHandler(BaseHTTPRequestHandler):
    def handle(self):
        if self.server.tls_context is None:
            # A TLS handshake need not contain a newline. Do not wait for
            # an HTTP request line or print binary handshake data in the log.
            self.connection.settimeout(15)
            try:
                first = self.rfile.peek(1)[:1]
            except socket.timeout:
                self.log_message("No request data received within 15 seconds.")
                return
            except ConnectionResetError:
                return
            if first == b"\x16":
                self.log_message("HTTPS on HTTP port %d. Use http:// with this server.",
                                 self.server.server_port)
                return
        super().handle()

    def do_GET(self):
        self.serve_page(send_body=True)

    def do_HEAD(self):
        self.serve_page(send_body=False)

    def serve_page(self, send_body):
        path = self.path.partition("?")[0]
        try:
            # Old bookmarks now land on the corresponding section of the presentation.
            old = re.fullmatch(r"/pages/([\w-]+)\.html", path)
            if old and old[1] in section_ids(read_source(ROOT / "template.html")):
                self.send_response(302)
                self.send_header("Location", "../index.html#" + old[1])
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            response = resource(path)
        except (ValueError, OSError) as exc:
            self.log_error("Site file error: %s", exc)
            self.send_error(500, "Cannot load site files")
            return
        if response is None:
            self.send_error(404)
            return
        content_type, page = response
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if send_body:
            self.wfile.write(page)


class SiteServer(ThreadingHTTPServer):
    tls_context = None
    diagnose = False

    def finish_request(self, request, client_address):
        if self.tls_context is None:
            if self.diagnose:
                print(f"TCP connected from {client_address[0]}:{client_address[1]}", flush=True)
            return super().finish_request(request, client_address)

        # Handshake in this connection's worker, never in the accept loop.
        request.settimeout(10)
        try:
            with self.tls_context.wrap_socket(request, server_side=True) as conn:
                conn.settimeout(30)
                super().finish_request(conn, client_address)
                conn.settimeout(2)
                conn.unwrap().close()
        except OSError:
            # Failed negotiation, a timeout or an early disconnect ends this
            # connection. Never interpret the same stream as plaintext.
            return


def check_http(server):
    """Verify both responses through the local listener while it serves."""
    host, port = server.server_address
    if host == "0.0.0.0":
        host = "127.0.0.1"
    for path in ("/health", "/"):
        conn = http.client.HTTPConnection(host, port, timeout=3)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            data = response.read()
            if response.status != 200 or data != resource(path)[1]:
                print(f"Local check failed for {path}: unexpected response (HTTP {response.status}).",
                      flush=True)
                return
            print(f"Local {path} OK (HTTP 200, {len(data):,} bytes)", flush=True)
        except (OSError, http.client.HTTPException) as exc:
            print(f"Local check failed for {path}: {exc}", flush=True)
            return
        finally:
            conn.close()
    print("Local checks passed. Now open /health on the phone and watch for TCP connected.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--host", default="0.0.0.0",
                        help="IPv4 bind address (default 0.0.0.0, all interfaces)")
    parser.add_argument("--port", type=int, default=9800,
                        help="TCP port (default 9800, 0 picks a free port)")
    parser.add_argument("--diagnose", action="store_true",
                        help="Check HTTP responses locally and log incoming TCP connections")
    parser.add_argument("--pq", action="store_true",
                        help="Require TLS 1.3 with X25519MLKEM768 and ML-DSA-87")
    parser.add_argument("--name", help="DNS name or IPv4 address on the PQ certificate (default localhost)")
    parser.add_argument("--cert", type=Path, help="Existing ML-DSA-87 certificate chain in PEM format")
    parser.add_argument("--key", type=Path, help="Matching PEM private key")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Choose a port between 0 and 65535.")
    if args.pq and args.diagnose:
        parser.error("--diagnose is for plain HTTP only.")
    if not args.pq and any(v is not None for v in (args.name, args.cert, args.key)):
        parser.error("--name, --cert and --key require --pq.")
    if (args.cert is None) != (args.key is None):
        parser.error("Provide both --cert and --key.")

    context = None
    if args.pq:
        try:
            from pq_tls import HAS_TLS_CONTROLS, build_context, check_runtime
            check_runtime()
            if not HAS_TLS_CONTROLS:
                # Older Python versions need a process-local OpenSSL profile
                # loaded before library initialization. Keep interpreter flags.
                policy = Path(__file__).resolve().with_name("pq-tls.cnf")
                if not policy.is_file():
                    parser.error("Missing pq-tls.cnf. Restore the TLS profile before starting.")
                if os.environ.get("OPENSSL_CONF") != str(policy):
                    argv = sys.orig_argv[1:] if hasattr(sys, "orig_argv") else sys.argv
                    os.execve(sys.executable, [sys.executable, *argv],
                              dict(os.environ, OPENSSL_CONF=str(policy)))
            name = args.name if args.name is not None else "localhost"
            context = build_context(name, args.cert, args.key)
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            parser.error(f"Cannot start PQ HTTPS. {exc}")
    try:
        home = resource("/")
        if not home or not home[1].strip():
            raise ValueError("The presentation is empty")
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot assemble the presentation. {exc}")
    try:
        server = SiteServer((args.host, args.port), PageHandler)
    except OSError as exc:
        parser.error(f"Cannot bind to {args.host}:{args.port}. {exc}")
    with server:
        server.tls_context = context
        server.diagnose = args.diagnose
        host, port = server.server_address
        print(f"Listening on {host}:{port}", flush=True)
        print(f"Initial HTML: {len(home[1]):,} bytes", flush=True)
        if context is not None:
            print("TLS 1.3 only | X25519MLKEM768 | ML-DSA-87", flush=True)
            print(f"Open https://{name}:{port}/", flush=True)
        elif host == "0.0.0.0":
            print(f"Open http://<server-public-ip>:{port}/ using your server's public IP.", flush=True)
            print(f"Phone check: http://<server-public-ip>:{port}/health (expect DeepSigma OK)", flush=True)
        else:
            print(f"Open http://{host}:{port}/", flush=True)
        print("Press Ctrl+C to stop.", flush=True)
        if server.diagnose:
            Thread(target=check_http, args=(server,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
