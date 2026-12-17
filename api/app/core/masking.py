"""Mask formats (Permissions Matrix §3, "Mask formats").

Audit payloads keep only IDs and masked values. They never keep raw personal data (R15-BR2).
"""

# The purge puts these in place of erased text and loan digits, so a screen shows why a value is missing (R16-BR2).
# The database function `tombstone_case_audit` writes the same word.
ERASED = "[erased]"
ERASED_LAST4 = "XXXX"


def mask_phone(phone: str | None) -> str | None:
    """Keep the first 2 and the last 2 digits of the 10-digit number: 98XXXXXX21."""
    if not phone:
        return None
    digits = "".join(c for c in phone if c.isdigit())[-10:]
    if len(digits) < 4:
        return "XXXXXXXXXX"
    return digits[:2] + "X" * (len(digits) - 4) + digits[-2:]


def mask_email(email: str | None) -> str | None:
    """Keep the first character of each part and the top-level domain: a***@g***.com."""
    if not email or "@" not in email:
        return None
    local, domain = email.split("@", 1)
    host, _, tld = domain.rpartition(".")
    if not host:
        host, tld = domain, ""
    masked = f"{local[:1]}***@{host[:1]}***"
    return f"{masked}.{tld}" if tld else masked


def mask_name(name: str | None) -> str | None:
    """The first letter of each word, each with a full stop: R. K. S."""
    if not name:
        return None
    if name == ERASED:
        return name
    return " ".join(f"{word[0].upper()}." for word in name.split() if word[0].isalnum())


def mask_loan_account_no(last4: str | None) -> str | None:
    """`XXXX` and the last 4 characters: XXXX4821."""
    return f"XXXX{last4}" if last4 else None
