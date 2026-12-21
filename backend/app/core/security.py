import hashlib
import secrets


def generate_api_key() -> str:
    """Generate a high-entropy API key."""
    return f"tomato_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """Return a one-way SHA-256 hash of an API key."""
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()