"""Crash-safe snapshots, exclusive application ownership and explicit recovery."""
from contextlib import closing
from pathlib import Path
import os
import shutil
import sqlite3
import tempfile
import time


class VaultBusyError(RuntimeError):
    pass


class VaultCorruptError(RuntimeError):
    pass


class VaultFileLock:
    def __init__(self, database):
        self.handle = None
        if str(database) == ':memory:':
            return
        handle = open(str(database)+'.lock', 'a+b')
        try:
            if handle.seek(0, os.SEEK_END) == 0:
                handle.write(b'0'); handle.flush()
            handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise VaultBusyError('This vault is already open in another app window. Close that window first.') from None
        self.handle = handle

    def close(self):
        if self.handle is not None:
            self.handle.close()
            self.handle = None


def check_integrity(connection):
    result = connection.execute('PRAGMA quick_check').fetchall()
    if result != [('ok',)]:
        raise VaultCorruptError('The vault failed its database integrity check.')


def backup_directory(path):
    return path.parent / ('.'+path.name+'-backups')


def check_backup(path):
    uri = path.resolve().as_uri()+'?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        check_integrity(connection)
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'settings', 'credentials'} <= tables:
            raise VaultCorruptError('Backup is not a Passcode Vault database.')


def create_snapshot(connection, path):
    """SQLite's backup API makes a consistent copy; replace only after checking it."""
    directory = backup_directory(path)
    directory.mkdir(exist_ok=True)
    latest, previous = directory/'latest.db', directory/'previous.db'
    fd, temp_name = tempfile.mkstemp(prefix='snapshot-', suffix='.tmp', dir=directory)
    os.close(fd)
    temporary = Path(temp_name)
    try:
        with closing(sqlite3.connect(temporary)) as target:
            connection.backup(target)
            check_integrity(target)
        check_backup(temporary)
        with temporary.open('r+b') as handle:
            os.fsync(handle.fileno())
        if latest.exists():
            os.replace(latest, previous)
        os.replace(temporary, latest)
    finally:
        temporary.unlink(missing_ok=True)


def clear_snapshots(path):
    directory = backup_directory(path)
    if directory.exists():
        for name in ('latest.db', 'previous.db'):
            (directory/name).unlink(missing_ok=True)
        for temporary in directory.glob('snapshot-*.tmp'):
            temporary.unlink()


def recover_database(path):
    """User-approved recovery: retain the damaged file, then install a verified copy."""
    path = Path(path)
    guard = VaultFileLock(path)
    try:
        candidates = [backup_directory(path)/name for name in ('latest.db', 'previous.db')]
        source = None
        for candidate in candidates:
            if not candidate.exists():
                continue
            try:
                check_backup(candidate)
                source = candidate
                break
            except (sqlite3.Error, VaultCorruptError):
                continue
        if source is None:
            raise VaultCorruptError('No verified local backup is available. Keep the damaged vault for recovery.')
        stamp = time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns())[-6:]
        quarantined = path.with_name(path.name+'.damaged-'+stamp)
        fd, name = tempfile.mkstemp(prefix='recovery-', suffix='.tmp', dir=path.parent)
        os.close(fd)
        temporary = Path(name)
        try:
            shutil.copyfile(source, temporary)
            check_backup(temporary)
            with temporary.open('r+b') as handle:
                os.fsync(handle.fileno())
            if path.exists():
                shutil.copy2(path, quarantined)
            # Retain any old journal alongside the damaged database. It must
            # never be replayed into the restored backup.
            for suffix in ('-journal', '-wal', '-shm'):
                sidecar = Path(str(path)+suffix)
                if sidecar.exists():
                    shutil.copy2(sidecar, Path(str(quarantined)+suffix))
                    sidecar.unlink()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return quarantined
    finally:
        guard.close()
