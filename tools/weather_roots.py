"""Export verified public weather-service roots from the system trust store.

Requires CPython 3.13+ (SSLSocket.get_verified_chain). Run on a trusted
computer with internet access. Re-run if the providers change their CA.
"""
import argparse
import socket
import ssl
import tempfile
from pathlib import Path

HOSTS = ("api.zippopotam.us", "api.open-meteo.com")


def roots():
    ctx = ssl.create_default_context()
    result = []
    for host in HOSTS:
        with socket.create_connection((host, 443), timeout=20) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as tls:
                chain = tls.get_verified_chain()
        if not chain:
            raise ValueError("Empty verified chain for " + host)
        pem = ssl.DER_cert_to_PEM_cert(chain[-1])
        # Require a self-issued root, never trust an intermediate as a root.
        with tempfile.NamedTemporaryFile(mode="w", suffix=".pem", delete=False) as f:
            f.write(pem)
            path = Path(f.name)
        try:
            cert = ssl._ssl._test_decode_cert(str(path))
            if cert["subject"] != cert["issuer"]:
                raise ValueError("System did not provide a root for " + host)
        finally:
            path.unlink()
        if pem not in result:
            result.append(pem)
    return "".join(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not hasattr(ssl.SSLSocket, "get_verified_chain"):
        parser.error("Python 3.13 or newer is required")
    bundle = roots()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(bundle, encoding="ascii")
    print("Verified weather CA bundle written to", args.output)
