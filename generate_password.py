"""Cryptographically secure password generation."""
import secrets
import string


class PasswordGenerator:
    def generate_password(self, length=20):
        if not 12 <= length <= 128:
            raise ValueError('Choose a length between 12 and 128.')
        groups = (string.ascii_lowercase, string.ascii_uppercase, string.digits, '!@#$%&*+-=?')
        while True:
            password = ''.join(secrets.choice(''.join(groups)) for _ in range(length))
            if all(any(c in group for c in password) for group in groups):
                return password
