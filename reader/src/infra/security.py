import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from src.domain.ports import PasswordHasher, TokenIssuer


class Pbkdf2Hasher(PasswordHasher):
    """Format `salt$hexkey` — compatible with existing stored hashes."""

    def hash(self, password: str) -> str:
        salt = secrets.token_hex(16)
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000).hex()
        return f"{salt}${key}"

    def verify(self, password: str, hashed: str) -> bool:
        try:
            salt, key = hashed.split("$")
            new = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000).hex()
            return secrets.compare_digest(key, new)
        except Exception:
            return False


class JwtTokenIssuer(TokenIssuer):
    def __init__(self, secret_key: str, algorithm: str = "HS256", expire_days: int = 90):
        self._secret, self._alg, self._days = secret_key, algorithm, expire_days

    def create(self, subject: str) -> str:
        exp = datetime.now(timezone.utc) + timedelta(days=self._days)
        return jwt.encode({"sub": subject, "exp": exp}, self._secret, algorithm=self._alg)

    def decode_subject(self, token: str) -> str | None:
        try:
            return jwt.decode(token, self._secret, algorithms=[self._alg]).get("sub")
        except JWTError:
            return None
