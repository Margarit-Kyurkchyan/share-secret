from passlib.context import CryptContext


class SecurityService:
    def __init__(self):
        self._pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash_password(self, plain: str) -> str:
        return self._pwd.hash(plain)

    def verify_password(self, plain: str, hashed: str) -> bool:
        return self._pwd.verify(plain, hashed)
