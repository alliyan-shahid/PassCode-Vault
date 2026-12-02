"""Portable launch, startup error handling and explicit backup recovery."""
import sys
import tkinter as tk
from tkinter import messagebox
from diagnostics import configure_logging, record_error
from paths import APP_DIR, DATABASE_PATH
from storage_safety import VaultCorruptError, VaultBusyError, recover_database


def _close_root():
    root = tk._default_root
    if root is not None:
        for timer in root.tk.call('after', 'info'):
            root.after_cancel(timer)
        root.destroy()


def _message(kind, title, text):
    root = tk.Tk()
    root.withdraw()
    try:
        return getattr(messagebox, kind)(title, text, parent=root)
    finally:
        root.destroy()


def _offer_recovery():
    approved = _message('askyesno', 'Restore local backup?',
        'The vault could not be opened safely. Restore its latest verified local backup?\n\n'
        'The damaged database will be retained separately. Changes after the backup may be missing. '
        'Use the vault password that was active when the backup was made.')
    if not approved:
        return False
    try:
        recover_database(DATABASE_PATH)
        return True
    except Exception as exc:
        record_error('backup recovery failed', exc)
        _message('showerror', 'Recovery could not finish',
            'No usable backup could be restored. Keep vault.db and its backup folder. '
            'Details were recorded in passcode-vault.log.')
        return False


def run():
    configure_logging()
    if '--self-check' in sys.argv:
        from self_check import run_self_check
        return run_self_check(APP_DIR/'PasscodeVault.check.json')
    if '--recover' in sys.argv and not _offer_recovery():
        return 1
    while True:
        app = None
        try:
            from app import App
            app = App()
            app.mainloop()
            return 0
        except VaultCorruptError as exc:
            record_error('vault integrity failure', exc)
            _close_root()
            if _offer_recovery():
                continue
            return 1
        except VaultBusyError as exc:
            _close_root()
            _message('showinfo', 'Vault already open', str(exc))
            return 1
        except Exception as exc:
            record_error('startup failed', exc)
            _close_root()
            _message('showerror', 'Passcode Vault could not start',
                'Keep the EXE and vault.db in a writable local folder. Check free disk space and folder permissions. '
                'Details were recorded in passcode-vault.log; the database has not been replaced.')
            return 1
        finally:
            if app is not None:
                try:
                    app.cancel_authentication()
                    app.auth_executor.shutdown(wait=False, cancel_futures=True)
                    app.vault.close()
                except Exception:
                    pass
