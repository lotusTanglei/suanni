import base64
import os
from cryptography.fernet import Fernet, InvalidToken


class CryptoError(RuntimeError):
    pass


def _get_fernet() -> Fernet:
    key = os.getenv("LLM_KEY_ENCRYPTION_KEY")
    if not key:
        raise CryptoError("缺少环境变量 LLM_KEY_ENCRYPTION_KEY")
    try:
        # 允许用户传 32 bytes 原始 key（做一次 base64 urlsafe）
        if len(key) == 32:
            key_bytes = base64.urlsafe_b64encode(key.encode("utf-8"))
        else:
            key_bytes = key.encode("utf-8")
        return Fernet(key_bytes)
    except Exception as e:
        raise CryptoError(f"无效的 LLM_KEY_ENCRYPTION_KEY: {e}")


def encrypt_api_key(api_key: str) -> str:
    f = _get_fernet()
    token = f.encrypt(api_key.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_api_key(token: str) -> str:
    f = _get_fernet()
    try:
        raw = f.decrypt(token.encode("utf-8"))
        return raw.decode("utf-8")
    except InvalidToken:
        raise CryptoError("api_key 密文解密失败（InvalidToken）")

