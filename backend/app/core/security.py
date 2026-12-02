import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt

# Salt secret for pseudonymization (can be configured via environment)
PSEUDO_SALT = os.getenv("PSEUDONYM_SALT", "upi_fraud_sec_salt_2026_demo").encode("utf-8")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "upi_riskguard_jwt_super_secret_key_demo_2026")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60 * 24  # 24 hours for development and testing

# Warn on startup if running in production with default secrets
if os.getenv("ENVIRONMENT", "development").lower() == "production":
    import warnings
    if JWT_SECRET_KEY == "upi_riskguard_jwt_super_secret_key_demo_2026":
        warnings.warn("CRITICAL: Default JWT_SECRET_KEY used in production environment! Set JWT_SECRET_KEY.", RuntimeWarning)
    if PSEUDO_SALT == b"upi_fraud_sec_salt_2026_demo":
        warnings.warn("CRITICAL: Default PSEUDONYM_SALT used in production environment! Set PSEUDONYM_SALT.", RuntimeWarning)


def sanitize_csv_cell(value: Any) -> Any:
    """
    Guards against CSV / Spreadsheet formula injection (CSV Injection).
    If a string cell starts with '=', '+', '-', '@', '\t', or '\r',
    it is prefixed with a single quote to prevent spreadsheet software (Excel, LibreOffice)
    from executing arbitrary formulas or external commands.
    """
    if isinstance(value, str):
        val = value.strip()
        if val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
            return f"'{val}"
        return val
    return value


def validate_password_strength(password: str) -> bool:
    """
    Enforces password complexity:
    - Minimum length 8 characters
    - At least one alphabetic character
    - At least one numeric digit
    """
    if not password or len(password) < 8:
        return False
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_letter and has_digit


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a signed JWT access token for authenticated users.
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=JWT_EXPIRATION_MINUTES)
    to_encode.update({"exp": expire, "iat": now})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decodes and validates a JWT token. Returns payload dict or None if invalid/expired.
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        return None


def hash_password(plain_password: str) -> str:
    """
    Securely hashes a password using PBKDF2-HMAC-SHA256 with a unique random salt.
    NEVER stores plaintext passwords.
    Format: pbkdf2_sha256$iterations$salt_hex$hash_hex
    """
    salt = os.urandom(16)
    iterations = 260000
    derived = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${derived.hex()}"


# Alias for compatibility with FastAPI security conventions
get_password_hash = hash_password


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """
    Verifies a password against a stored PBKDF2-HMAC-SHA256 hash using constant-time comparison.
    """
    try:
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_hash = bytes.fromhex(parts[3])
        derived = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(derived, expected_hash)
    except Exception:
        return False


def tokenize_identifier(identifier: str, prefix: str = "tok") -> str:
    """
    Produces a deterministic, irreversible tokenized pseudonym for a payer/payee/device.
    """
    if not identifier:
        identifier = "unknown_entity"
    digest = hashlib.sha256(PSEUDO_SALT + identifier.strip().lower().encode("utf-8")).hexdigest()
    return f"{prefix}_{digest[:16]}"


def mask_vpa(vpa: str) -> str:
    """
    Masks a UPI VPA for safe privacy-preserving display (e.g., 'rahul.sharma@okhdfcbank' -> 'r***a@okhdfcbank').
    """
    if not vpa or "@" not in vpa:
        return "u***r@upi"
    handle, bank = vpa.split("@", 1)
    if len(handle) <= 2:
        masked_handle = handle[0] + "***"
    else:
        masked_handle = handle[0] + "***" + handle[-1]
    return f"{masked_handle}@{bank}"


def hash_ip_address(ip: str) -> str:
    """
    Pseudonymizes client IP address to prevent network tracking while retaining clustering ability.
    """
    if not ip:
        ip = "127.0.0.1"
    digest = hashlib.sha256(PSEUDO_SALT + ip.strip().encode("utf-8")).hexdigest()
    return f"ip_hash_{digest[:16]}"
