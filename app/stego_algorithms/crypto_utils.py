import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

ENC_PREFIX = "ENC1:"


def _derive_key(password: str) -> bytes:
    """Turn a plain-text password into a Fernet-compatible key.

    This is a simple, deterministic key derivation good enough for a
    learning project. It is not a substitute for a proper KDF such as
    PBKDF2/Argon2 in a production system (see README "Security notes").
    """
    digest = hashlib.sha256(password.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_message(message: str, password: str) -> str:
    """Encrypt `message` with `password`, returns text safe to embed in audio."""
    key = _derive_key(password)
    token = Fernet(key).encrypt(message.encode("utf-8"))
    return ENC_PREFIX + token.decode("utf-8")


def is_encrypted(payload: str) -> bool:
    return payload.startswith(ENC_PREFIX)


def decrypt_message(payload: str, password: str) -> str:
    """Decrypt a payload produced by encrypt_message. Raises ValueError on failure."""
    if not is_encrypted(payload):
        return payload

    if not password:
        raise ValueError("This message is password protected. Enter the password to reveal it.")

    token = payload[len(ENC_PREFIX):].encode("utf-8")
    key = _derive_key(password)
    try:
        return Fernet(key).decrypt(token).decode("utf-8")
    except (InvalidToken, ValueError):
        raise ValueError("Wrong password, or the file does not contain a message encrypted with this app.")
