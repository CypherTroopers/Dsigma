"""TLS setup for the opt-in DeepSigma demo. All cryptography is handled by OpenSSL."""

import ipaddress
import re
import ssl
import subprocess
import tempfile
from pathlib import Path

HAS_TLS_CONTROLS = (hasattr(ssl.SSLContext, "set_groups")
                    and hasattr(ssl.SSLContext, "set_server_sigalgs"))


def _configure(context):
    # Older interpreters inherit the same settings from pq-tls.cnf.
    if HAS_TLS_CONTROLS:
        context.set_groups("X25519MLKEM768")
        context.set_server_sigalgs("mldsa87")


def _subject_alt_name(name):
    try:
        address = ipaddress.IPv4Address(name)
    except ValueError:
        label = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
        if (len(name) > 253 or re.fullmatch(r"[0-9.]+", name)
                or not all(re.fullmatch(label, part) for part in name.split("."))):
            raise ValueError("Use an ASCII DNS name or a specific IPv4 address.") from None
        if name.lower() == "localhost":
            return "DNS:localhost,IP:127.0.0.1"
        return "DNS:" + name
    if address.is_unspecified:
        raise ValueError("Use the server's actual address for --name, not 0.0.0.0.")
    return "IP:" + str(address)


def _demo_identity(name, san):
    """Create a private, reusable test identity outside the checkout."""
    base = Path.home() / ".deepsigma" / "tls"
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = base / name.lower()
    if not directory.exists():
        # Publish both files together. Never overwrite a previous identity.
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            staged = Path(tmp)
            cmd = [
                "openssl", "req", "-x509", "-newkey", "ML-DSA-87", "-noenc",
                "-keyout", str(staged / "server.key"), "-out", str(staged / "server.crt"),
                "-days", "90", "-subj", "/CN=DeepSigma demo",
                "-addext", "subjectAltName=" + san,
                "-addext", "basicConstraints=critical,CA:FALSE",
                "-addext", "keyUsage=critical,digitalSignature",
                "-addext", "extendedKeyUsage=serverAuth",
            ]
            try:
                subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=30)
            except FileNotFoundError as exc:
                raise RuntimeError("Install the OpenSSL 3.5+ CLI to generate a demo certificate.") from exc
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("OpenSSL timed out generating the demo certificate.") from exc
            except subprocess.CalledProcessError as exc:
                detail = exc.stderr.decode(errors="replace").strip()[:300]
                raise RuntimeError(f"Check the OpenSSL 3.5+ CLI. {detail}") from exc
            (staged / "server.key").chmod(0o600)
            staged.rename(directory)

    cert, key = directory / "server.crt", directory / "server.key"
    if not cert.is_file() or not key.is_file():
        raise RuntimeError(f"Incomplete identity in {directory}. Restore the pair or move the directory aside.")
    print(f"Self-signed demo certificate: {cert}", flush=True)
    return cert, key


def _handshake(server, client, name):
    """Check the actual Python TLS contexts in memory before opening a port."""
    to_server, to_client = ssl.MemoryBIO(), ssl.MemoryBIO()
    peer = client.wrap_bio(to_client, to_server, server_hostname=name)
    local = server.wrap_bio(to_server, to_client, server_side=True)
    pending = [peer, local]
    for _ in range(8):
        for endpoint in pending.copy():
            try:
                endpoint.do_handshake()
                pending.remove(endpoint)
            except ssl.SSLWantReadError:
                pass
        if not pending:
            break
    else:
        raise RuntimeError("TLS handshake did not complete.")
    if local.version() != "TLSv1.3" or peer.version() != "TLSv1.3":
        raise RuntimeError("TLS 1.3 self-test did not complete.")
    if hasattr(local, "group") and (local.group() or "").lower() != "x25519mlkem768":
        raise RuntimeError("Unexpected TLS group.")
    if hasattr(local, "server_sigalg"):
        if (local.server_sigalg() or "").lower().replace("-", "") != "mldsa87":
            raise RuntimeError("Unexpected TLS signature algorithm.")


def _check_policy(context, cert, name):
    # Pin the local leaf for this startup check only. Network clients must
    # independently verify the server certificate and hostname.
    client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    _configure(client)
    client.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    client.load_verify_locations(cafile=str(cert))
    _handshake(context, client, name)

    # Reject Python builds that ignored the dedicated OpenSSL configuration.
    if hasattr(client, "set_groups"):
        client.set_groups("X25519")
    else:
        client.set_ecdh_curve("X25519")
    try:
        _handshake(context, client, name)
    except ssl.SSLError as exc:
        if exc.reason == "NO_SUITABLE_KEY_SHARE":
            return
        raise
    raise RuntimeError("The TLS provider did not enforce the hybrid group.")


def check_runtime():
    if (not hasattr(ssl, "VERIFY_X509_PARTIAL_CHAIN")
            or not ssl.OPENSSL_VERSION.startswith("OpenSSL ")
            or ssl.OPENSSL_VERSION_INFO < (3, 5, 0)):
        raise RuntimeError(f"Use Python 3.10+ linked to OpenSSL 3.5+. Found {ssl.OPENSSL_VERSION}.")


def build_context(name, cert, key):
    san = _subject_alt_name(name)
    if cert is None:
        cert, key = _demo_identity(name, san)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    _configure(context)
    context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3
    context.num_tickets = 0  # Require a full authenticated handshake every time.
    context.set_alpn_protocols(["http/1.1"])
    context.load_cert_chain(str(cert), str(key))
    _check_policy(context, cert, name)
    return context
