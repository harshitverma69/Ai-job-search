import base64
import hashlib
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


class EncryptionService:
    """Encrypt/decrypt sensitive profile and credential fields."""

    def __init__(self) -> None:
        settings = get_settings()
        key_material = hashlib.sha256(settings.encryption_key.encode()).digest()
        self._fernet = Fernet(base64.urlsafe_b64encode(key_material))

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._fernet.decrypt(ciphertext.encode()).decode()
        except InvalidToken as exc:
            raise ValueError("Failed to decrypt data") from exc

    def encrypt_dict_fields(self, data: dict[str, Any], fields: list[str]) -> dict[str, Any]:
        result = dict(data)
        for field in fields:
            if field in result and result[field]:
                result[field] = self.encrypt(str(result[field]))
        return result

    def decrypt_dict_fields(self, data: dict[str, Any], fields: list[str]) -> dict[str, Any]:
        result = dict(data)
        for field in fields:
            if field in result and result[field]:
                result[field] = self.decrypt(str(result[field]))
        return result
