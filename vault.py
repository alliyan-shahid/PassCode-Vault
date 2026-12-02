"""Encrypted SQLite vault; credential fields never reach SQL as plaintext."""
import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
from storage_safety import (VaultFileLock, VaultCorruptError, check_integrity, create_snapshot, clear_snapshots)
from diagnostics import record_error


class AuthenticationError(ValueError):
    pass


class Vault:
    def __init__(self, path):
        self.path = Path(path)
        self._persistent = str(path) != ':memory:'
        self._cipher = None
        self.backup_warning = None
        self.db = None
        self._guard = VaultFileLock(path)
        try:
            existed = self._persistent and self.path.exists()
            if existed and self.path.stat().st_size == 0:
                raise VaultCorruptError('The existing vault file is empty. It has been preserved for recovery.')
            self.db = sqlite3.connect(self.path, timeout=5)
            check_integrity(self.db)
            tables = {row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            if (tables or existed) and tables != {'settings', 'credentials'}:
                raise VaultCorruptError('Unexpected vault schema. The original file has been preserved.')
            schema_version = self.db.execute('PRAGMA user_version').fetchone()[0]
            if schema_version > 1:
                raise ValueError('This vault was created by a newer app version.')
            self.db.execute('PRAGMA journal_mode=DELETE')
            self.db.execute('PRAGMA synchronous=EXTRA')
            self.db.execute('PRAGMA secure_delete=ON')
            self.db.execute('PRAGMA busy_timeout=5000')
            self.db.executescript('''
                CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), salt BLOB NOT NULL, verifier BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS credentials (id INTEGER PRIMARY KEY, payload BLOB NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            ''')
            for table, required in (('settings', {'id', 'salt', 'verifier'}),
                                    ('credentials', {'id', 'payload', 'updated'})):
                columns = {row[1] for row in self.db.execute(f'PRAGMA table_info({table})')}
                if not required <= columns:
                    raise VaultCorruptError('Vault schema is damaged. The original file has been preserved.')
            self.db.execute('SELECT salt, verifier FROM settings LIMIT 1')
            self.db.execute('SELECT id, payload, updated FROM credentials LIMIT 1')
            if not self.initialized and self.db.execute('SELECT 1 FROM credentials LIMIT 1').fetchone():
                raise VaultCorruptError('Vault setup data is missing. Saved records were preserved.')
            if schema_version != 1:
                self.db.execute('PRAGMA user_version=1')
        except Exception as exc:
            if self.db is not None:
                self.db.close()
            self._guard.close()
            if isinstance(exc, sqlite3.DatabaseError) and getattr(exc, 'sqlite_errorcode', None) in (11, 26):
                raise VaultCorruptError('The vault database is damaged. The original file has been preserved.') from exc
            raise

    @contextmanager
    def _write(self, resetting=False):
        self.backup_warning = None
        if self._persistent and self.initialized and not resetting:
            try:
                create_snapshot(self.db, self.path)
            except (OSError, sqlite3.Error, VaultCorruptError) as exc:
                record_error('pre-write backup failed', exc)
                raise ValueError('Could not create a safety backup. Check free disk space and folder permissions; nothing was changed.') from exc
        with self.db:
            yield
        if self._persistent:
            try:
                if resetting:
                    clear_snapshots(self.path)
                create_snapshot(self.db, self.path)
            except (OSError, sqlite3.Error, VaultCorruptError) as exc:
                record_error('post-write backup failed', exc)
                self.backup_warning = 'The change was saved, but local backups could not be updated. Check disk space and folder permissions.'

    def ensure_backup(self):
        if self._persistent:
            try:
                create_snapshot(self.db, self.path)
            except (OSError, sqlite3.Error, VaultCorruptError) as exc:
                record_error('session backup failed', exc)
                self.backup_warning = 'Local backup could not be updated. Check free disk space and folder permissions.'

    @property
    def initialized(self):
        return self.db.execute('SELECT 1 FROM settings WHERE id=1').fetchone() is not None

    @staticmethod
    def _derive(password, salt):
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode('utf-8'))
        return Fernet(base64.urlsafe_b64encode(key))

    @staticmethod
    def validate_master(password):
        if len(password) < 12:
            raise ValueError('Use at least 12 characters for your vault password.')

    def setup(self, password):
        if self.initialized:
            raise ValueError('This vault already has a vault password.')
        self.validate_master(password)
        salt = os.urandom(16)
        cipher = self._derive(password, salt)
        with self._write():
            self.db.execute('INSERT INTO settings VALUES (1, ?, ?)', (salt, cipher.encrypt(b'vault-unlock-v1')))
        self._cipher = cipher

    def _authenticate(self, password):
        from cryptography.fernet import InvalidToken
        row = self.db.execute('SELECT salt, verifier FROM settings WHERE id=1').fetchone()
        if row is None:
            raise AuthenticationError('Create vault first.')
        cipher = self._derive(password, row[0])
        try:
            if cipher.decrypt(row[1]) != b'vault-unlock-v1':
                raise InvalidToken
        except InvalidToken:
            raise AuthenticationError('Incorrect vault password or damaged vault.') from None
        return cipher

    def unlock(self, password):
        self._cipher = self._authenticate(password)

    def authentication_challenge(self, password):
        """Read SQLite on its owning thread; only key derivation runs elsewhere."""
        row = self.db.execute('SELECT salt, verifier FROM settings WHERE id=1').fetchone()
        if row is None:
            self.validate_master(password)
            return os.urandom(16), None, True
        return row[0], row[1], False

    @classmethod
    def derive_session(cls, password, salt, verifier):
        """Pure crypto operation: safe to execute without access to SQLite/Tk."""
        from cryptography.fernet import InvalidToken
        cipher = cls._derive(password, salt)
        if verifier is not None:
            try:
                if cipher.decrypt(verifier) != b'vault-unlock-v1':
                    raise InvalidToken
            except InvalidToken:
                raise AuthenticationError('Incorrect vault password or damaged vault.') from None
        return cipher

    def finish_session(self, cipher, salt, creating):
        if creating:
            if self.initialized:
                raise AuthenticationError('Vault changed. Please try again.')
            with self._write():
                self.db.execute('INSERT INTO settings VALUES (1, ?, ?)',
                                (salt, cipher.encrypt(b'vault-unlock-v1')))
        else:
            row = self.db.execute('SELECT salt FROM settings WHERE id=1').fetchone()
            if row is None or row[0] != salt:
                raise AuthenticationError('Vault changed. Please try again.')
        self._cipher = cipher

    def lock(self):
        self._cipher = None

    def _require_unlocked(self):
        if self._cipher is None:
            raise AuthenticationError('Unlock vault first.')
        return self._cipher

    def entries(self):
        cipher = self._require_unlocked()
        return [dict(json.loads(cipher.decrypt(payload)), id=id_, updated=updated)
                for id_, payload, updated in self.db.execute('SELECT id, payload, updated FROM credentials ORDER BY updated DESC, id DESC')]

    def save(self, website, username, password, notes='', entry_id=None):
        cipher = self._require_unlocked()
        if not website.strip() or not username.strip() or not password:
            raise ValueError('Website, username and password are required.')
        payload = cipher.encrypt(json.dumps(dict(website=website.strip(), username=username.strip(), password=password, notes=notes)).encode())
        with self._write():
            if entry_id is None:
                return self.db.execute('INSERT INTO credentials(payload) VALUES (?)', (payload,)).lastrowid
            cursor = self.db.execute('UPDATE credentials SET payload=?, updated=CURRENT_TIMESTAMP WHERE id=?', (payload, entry_id))
            if cursor.rowcount != 1:
                raise ValueError('This entry no longer exists.')
        return entry_id

    def delete(self, entry_id):
        self._require_unlocked()
        with self._write():
            self.db.execute('DELETE FROM credentials WHERE id=?', (entry_id,))

    def change_master(self, current, new):
        self._require_unlocked()
        old_cipher = self._authenticate(current)
        self.validate_master(new)
        salt = os.urandom(16)
        cipher = self._derive(new, salt)
        records = [(cipher.encrypt(old_cipher.decrypt(payload)), id_)
                   for id_, payload in self.db.execute('SELECT id, payload FROM credentials')]
        with self._write():
            self.db.executemany('UPDATE credentials SET payload=? WHERE id=?', records)
            self.db.execute('UPDATE settings SET salt=?, verifier=? WHERE id=1', (salt, cipher.encrypt(b'vault-unlock-v1')))
        self._cipher = cipher

    def close(self):
        self.lock()
        try:
            self.db.close()
        finally:
            self._guard.close()

    def reset(self, password):
        """Authenticate before atomically clearing credentials and setup data."""
        self._require_unlocked()
        self._authenticate(password)
        with self._write(resetting=True):
            self.db.execute('DELETE FROM credentials')
            self.db.execute('DELETE FROM settings')
        self.lock()
