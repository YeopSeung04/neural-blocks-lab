import re
import secrets

import pyotp
from cryptography.fernet import Fernet, InvalidToken


class MfaConfigurationError(RuntimeError):
    pass


class MfaCipher:
    def __init__(self, key):
        if not key:
            self.fernet = None
            return
        try:
            self.fernet = Fernet(str(key).encode("ascii"))
        except (ValueError, TypeError) as error:
            raise MfaConfigurationError(
                "NBL_MFA_KEY must be a valid Fernet key"
            ) from error

    def encrypt(self, value):
        if not self.fernet:
            raise MfaConfigurationError("NBL_MFA_KEY is required to configure MFA")
        return self.fernet.encrypt(value.encode("ascii")).decode("ascii")

    def decrypt(self, value):
        if not self.fernet:
            raise MfaConfigurationError("NBL_MFA_KEY is required to use MFA")
        try:
            return self.fernet.decrypt(value.encode("ascii")).decode("ascii")
        except (InvalidToken, ValueError) as error:
            raise MfaConfigurationError("Stored MFA secret cannot be decrypted") from error


def new_totp_secret():
    return pyotp.random_base32()


def provisioning_uri(secret, email, issuer):
    return pyotp.TOTP(secret).provisioning_uri(
        name=email,
        issuer_name=issuer,
    )


def verify_totp(secret, code):
    normalized = re.sub(r"\s+", "", str(code or ""))
    if not re.fullmatch(r"\d{6}", normalized):
        return False
    return bool(pyotp.TOTP(secret).verify(normalized, valid_window=1))


def new_recovery_codes(count=10):
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    codes = []
    for _ in range(count):
        raw = "".join(secrets.choice(alphabet) for _ in range(12))
        codes.append("-".join((raw[:4], raw[4:8], raw[8:])))
    return codes


def normalize_recovery_code(value):
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())
