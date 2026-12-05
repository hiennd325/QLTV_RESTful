import base64
import hashlib
import hmac
import json
import time

SECRET_KEY = "libmaster_secret_key_change_in_production"
TOKEN_EXPIRY_SECONDS = 86400 * 7


def create_token(payload: dict) -> str:
    body = {**payload, "exp": int(time.time()) + TOKEN_EXPIRY_SECONDS}
    encoded = base64.urlsafe_b64encode(json.dumps(body).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET_KEY.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return f"{encoded}.{sig}"


def verify_token(token: str) -> dict | None:
    # ponytail: upgrade to PyJWT/cryptography if asymmetric signing or public JWKS is needed
    try:
        encoded, sig = token.split(".")
        expected = hmac.new(SECRET_KEY.encode(), encoded.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        encoded += "=" * (-len(encoded) % 4)
        data = json.loads(base64.urlsafe_b64decode(encoded.encode()).decode())
        return data if data.get("exp", 0) >= time.time() else None
    except Exception:
        return None
