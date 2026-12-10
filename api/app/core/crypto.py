"""Encryption of personal fields and blind indexes (R16-BR3, R16-BR5).

Rules:
- Phone, email, address and loan account number are encrypted with AES-256-GCM before they go to
  PostgreSQL. Each value is stored with the ID of the key that encrypted it.
- New values always use the current key (PII_ENC_KEY, PII_ENC_KEY_ID). The previous key
  (PII_ENC_KEY_PREVIOUS, PII_ENC_KEY_PREVIOUS_ID) only decrypts, so a key can rotate
  (Decision Log 2026-12-09).
- Phone and loan account number also get an HMAC-SHA-256 blind index with a second, separate key
  (PII_BIDX_KEY). Thus a lookup or a UNIQUE check works without the plain value.
- The keys are in the environment only, never in the repository, the database or the vault (R16-BR5).

Format (Decision Log 2026-12-09):
- A stored value is: 12-byte random nonce || ciphertext || 16-byte tag.
- The associated data is "recoveriq:<lender_id>:<column>". Thus a value copied to another column or to
  another lender does not decrypt.
- A blind index is HMAC-SHA-256(PII_BIDX_KEY, "<lender_id>:<kind>:<normalised value>"). The same phone
  in two lenders gets two different indexes.
- Each key is 32 random bytes, written in base64.
"""

import base64
import binascii
import hashlib
import hmac
import os
import re
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PHONE = re.compile(r"^\+[1-9]\d{7,14}$")  # E.164 (E6)


class CryptoError(Exception):
    """A key is missing or wrong, or a value does not decrypt."""


def _key(name: str) -> bytes:
    raw = os.environ.get(name, "")
    try:
        key = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        key = b""
    if len(key) != 32:
        raise CryptoError(f"{name} must be 32 random bytes in base64 (R16-BR5).")
    return key


def _keys() -> tuple[str, dict[str, bytes], bytes]:
    """(current key ID, every key by ID, blind-index key). Read each time, so a test can change them."""
    current_id = os.environ.get("PII_ENC_KEY_ID", "").strip()
    if not current_id:
        raise CryptoError("Set PII_ENC_KEY_ID (R16-BR3).")
    keys = {current_id: _key("PII_ENC_KEY")}
    previous_id = os.environ.get("PII_ENC_KEY_PREVIOUS_ID", "").strip()
    if previous_id:
        if previous_id == current_id:
            raise CryptoError("PII_ENC_KEY_PREVIOUS_ID must differ from PII_ENC_KEY_ID.")
        keys[previous_id] = _key("PII_ENC_KEY_PREVIOUS")
    bidx = _key("PII_BIDX_KEY")
    if bidx in keys.values():
        raise CryptoError("PII_BIDX_KEY must be a separate key (R16-BR3).")
    return current_id, keys, bidx


def check_keys() -> None:
    """Raise CryptoError if the keys are missing or wrong. The API runs it at start."""
    _keys()


def _aad(lender_id, column: str) -> bytes:
    return f"recoveriq:{lender_id}:{column}".encode()


def encrypt(value: str, *, lender_id, column: str) -> tuple[bytes, str]:
    """Return (stored value, key ID) for one personal field."""
    key_id, keys, _ = _keys()
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(keys[key_id]).encrypt(nonce, value.encode(), _aad(lender_id, column))
    return nonce + ciphertext, key_id


def decrypt(stored: bytes, key_id: str, *, lender_id, column: str) -> str:
    _, keys, _ = _keys()
    key = keys.get(key_id)
    if key is None:
        raise CryptoError(f"No key with the ID {key_id!r}. Set it as PII_ENC_KEY_PREVIOUS (R16-BR3).")
    stored = bytes(stored)
    try:
        return AESGCM(key).decrypt(stored[:12], stored[12:], _aad(lender_id, column)).decode()
    except InvalidTag:
        raise CryptoError(f"The value in {column} does not decrypt with the key {key_id!r}.") from None


def normalise_phone(phone: str) -> str:
    phone = re.sub(r"[\s-]", "", phone)
    if not PHONE.match(phone):
        raise ValueError("The phone number must be in E.164 format, for example +919800000021.")
    return phone


def normalise_loan_account_no(number: str) -> str:
    number = re.sub(r"\s", "", number).upper()
    if not number:
        raise ValueError("The loan account number is empty.")
    return number


def blind_index(value: str, *, lender_id, kind: str) -> bytes:
    """`kind` is "phone" or "loan_account_no". Give the normalised value."""
    _, _, bidx = _keys()
    return hmac.new(bidx, f"{lender_id}:{kind}:{value}".encode(), hashlib.sha256).digest()
