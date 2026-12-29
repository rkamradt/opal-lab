#!/usr/bin/env python3
"""Lab-only token maker. Needs only Python 3 and openssl.

  tokens.py init     make a signing key and write its public half into the policy
  tokens.py alice    print a one-hour token for alice
"""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = ROOT / "keys" / "lab.pem"
ROLES = {"alice": ["buyer"], "bob": ["viewer"], "carol": ["buyer"], "dave": ["buyer"]}


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def openssl(*args, stdin=None):
    return subprocess.run(["openssl", *args], input=stdin, check=True, capture_output=True).stdout


def init():
    KEY.parent.mkdir(exist_ok=True)
    if not KEY.exists():
        openssl("genrsa", "-out", str(KEY), "2048")
        KEY.chmod(0o600)
    modulus = openssl("rsa", "-in", str(KEY), "-noout", "-modulus").decode().strip().split("=")[1]
    jwks = {"keys": [{"kty": "RSA", "alg": "RS256", "use": "sig", "kid": "lab",
                      "n": b64(bytes.fromhex(modulus)), "e": "AQAB"}]}
    target = ROOT / "policy" / "jwks" / "data.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(jwks, indent=2) + "\n")
    print(f"wrote {target.relative_to(ROOT)}")


def token(user):
    now = int(time.time())
    head = b64(json.dumps({"alg": "RS256", "typ": "JWT", "kid": "lab"}).encode())
    body = b64(json.dumps({"iss": "opal-lab", "aud": "orders", "sub": user,
                           "roles": ROLES.get(user, []), "iat": now, "exp": now + 3600}).encode())
    signed = f"{head}.{body}"
    print(f"{signed}.{b64(openssl('dgst', '-sha256', '-sign', str(KEY), stdin=signed.encode()))}")


if len(sys.argv) != 2:
    sys.exit(__doc__)
init() if sys.argv[1] == "init" else token(sys.argv[1])
