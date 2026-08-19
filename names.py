import ipaddress
import re

DOMAIN_CAP = 5

# Leftmost labels we will never let students use (infrastructure or confusion).
RESERVED_LABELS = frozenset(
    {
        "awsdns",
        "www",
        "mail",
        "email",
        "smtp",
        "imap",
        "ftp",
        "ns",
        "ns1",
        "ns2",
        "dns",
        "api",
        "admin",
        "localhost",
        "wildcard",
    }
)

# Single DNS label: letters, digits, hyphens; not starting or ending with hyphen.
_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def is_reserved_label(label):
    return label.lower() in RESERVED_LABELS


def is_valid_prefix(prefix):
    """Empty prefix is the student's primary hostname. Otherwise one DNS label."""
    if prefix == "":
        return True
    if prefix != prefix.lower():
        return False
    if is_reserved_label(prefix):
        return False
    return _LABEL.fullmatch(prefix) is not None


def fqdn_for(username, prefix, zone):
    zone = zone.lstrip(".")
    if prefix:
        return f"{prefix}.{username}.{zone}"
    return f"{username}.{zone}"


def normalize_prefix(value):
    return (value or "").strip().lower()


def parse_ipv4(value):
    try:
        return str(ipaddress.IPv4Address((value or "").strip()))
    except ValueError:
        return None
