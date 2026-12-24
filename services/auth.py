"""Login and password storage."""

import hashlib
import hmac
import secrets

from errors import ValidationError
from models import User
from validators import clean_password, clean_text

ITERATIONS = 100_000


def hash_password(password, salt):
    """A one way hash: the password itself is never stored."""
    result = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), bytes.fromhex(salt), ITERATIONS
    )
    return result.hex()


class AuthService:
    def __init__(self, db):
        self.db = db

    def insert_user(self, connection, username, password, role, student_id=None):
        """Needs an open transaction, so a student and the login save together."""
        # A new random salt gives equal passwords different hashes.
        salt = secrets.token_hex(16)
        connection.execute(
            'INSERT INTO users (username, salt, password_hash, role, student_id) '
            'VALUES (?, ?, ?, ?, ?)',
            (username, salt, hash_password(password, salt), role, student_id),
        )

    def create_admin(self, username, password):
        username = clean_text(username, 'Username').lower()
        password = clean_password(password)
        with self.db.transaction() as connection:
            self.insert_user(connection, username, password, 'admin')

    def login(self, username, password):
        row = self.db.query_one(
            'SELECT * FROM users WHERE username = ?', (username.strip().lower(),)
        )
        # The same message in both cases, so it does not tell which one is wrong.
        if row is None or not hmac.compare_digest(
            row['password_hash'], hash_password(password, row['salt'])
        ):
            raise ValidationError('Wrong username or password.')
        return User(row['username'], row['role'], row['student_id'])
