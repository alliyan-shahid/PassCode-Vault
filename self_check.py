"""Safe installed-build diagnostic; uses temporary test vaults only."""
import json
from pathlib import Path
import tempfile
import time


def run_self_check(report_path):
    from vault import Vault, AuthenticationError
    from storage_safety import (VaultBusyError, VaultCorruptError, backup_directory,
                                check_backup, recover_database)
    checks = []
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='PasscodeVault-check-') as directory:
            path = Path(directory)/'vault.db'
            password = 'temporary diagnostic passphrase'
            vault = Vault(path)
            try:
                vault.setup(password)
                entry = vault.save('diagnostic.example', 'diagnostic-user', 'temporary-test-secret')
                assert vault.db.execute('PRAGMA synchronous').fetchone()[0] == 3
                assert vault.db.execute('PRAGMA journal_mode').fetchone()[0] == 'delete'
                checks.append('durable SQLite configuration')
                try:
                    Vault(path)
                    raise AssertionError('Second writer was not blocked')
                except VaultBusyError:
                    checks.append('single-instance vault lock')
                vault.save('updated.example', 'diagnostic-user', 'changed-test-secret', entry_id=entry)
                assert len(vault.entries()) == 1
                assert b'changed-test-secret' not in path.read_bytes()
                checks.append('encrypted credential updates')
                check_backup(backup_directory(path)/'latest.db')
                check_backup(backup_directory(path)/'previous.db')
                assert vault.backup_warning is None
                checks.append('verified encrypted backup snapshots')
                try:
                    vault.reset('incorrect password')
                    raise AssertionError('Unauthenticated reset was accepted')
                except AuthenticationError:
                    assert len(vault.entries()) == 1
                    checks.append('authenticated reset protection')
                vault.change_master(password, 'replacement diagnostic passphrase')
                vault.lock()
                try:
                    vault.unlock(password)
                    raise AssertionError('Old password still opens the current vault')
                except AuthenticationError:
                    pass
                vault.unlock('replacement diagnostic passphrase')
                assert vault.entries()[0]['password'] == 'changed-test-secret'
                checks.append('atomic password rotation')
            finally:
                vault.close()
            damaged_bytes = b'deliberately damaged diagnostic database'
            path.write_bytes(damaged_bytes)
            try:
                Vault(path)
                raise AssertionError('Damaged database was silently accepted')
            except VaultCorruptError:
                assert path.read_bytes() == damaged_bytes
                checks.append('corruption detection without overwrite')
            quarantine = recover_database(path)
            assert quarantine.read_bytes() == damaged_bytes
            vault = Vault(path)
            try:
                vault.unlock('replacement diagnostic passphrase')
                assert vault.entries()[0]['password'] == 'changed-test-secret'
                checks.append('backup recovery with damaged-file preservation')
                vault.reset('replacement diagnostic passphrase')
                assert not vault.initialized
                assert not (backup_directory(path)/'previous.db').exists()
                vault.setup('new diagnostic vault passphrase')
                assert vault.entries() == []
                checks.append('reset and fresh setup')
            finally:
                vault.close()
            from app import App
            app = App(Path(directory)/'gui.db')
            try:
                app.geometry('1050x700')
                app.update()
                assert app.auth_master.winfo_exists()
                app.vault.setup(password)
                app.unlocked = True
                app.dashboard()
                app.update()
                app.website.insert(0, 'diagnostic.example')
                app.username.insert(0, 'diagnostic-user')
                app.generate()
                assert app.save_entry()
                app.password.eye_control.invoke()
                app.update()
                assert len(app.records) == 1
                app.lock()
                app.update()
                assert not app.unlocked
                checks.append('packaged UI, icons, artwork, entry editing and locking')
            finally:
                app.editor_snapshot = None
                app.close()
        report = {'ok': True, 'checks': checks, 'elapsed_seconds': round(time.monotonic()-started, 2)}
        code = 0
    except Exception as exc:
        from diagnostics import record_error
        record_error('self-check failed', exc)
        report = {'ok': False, 'checks': checks, 'error_type': type(exc).__name__}
        code = 1
    Path(report_path).write_text(json.dumps(report, indent=2), encoding='utf-8')
    return code
