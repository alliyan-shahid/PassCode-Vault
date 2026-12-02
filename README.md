# Passcode Vault

A portable Windows password manager with encrypted SQLite credentials.

## Portable EXE

The clean distribution is `release/PasscodeVault-Fresh.zip`. Extract the entire
ZIP, then open `PasscodeVault.exe` and set a new vault password.

Keep the `_internal` folder beside `PasscodeVault.exe`: this fast portable build
loads its bundled libraries directly instead of extracting an archive on launch.
No Python installation is required on the destination Windows computer.

Use a writable local folder. Saved data is created in `vault.db` beside the EXE,
with encrypted recovery snapshots in `.vault.db-backups`. Close the app before
moving the whole folder; include those data files to retain your saved passwords.
The project and supplied ZIP contain no saved vault or logins.

This is an unsigned Windows portable release intended for personal use. A public
release still needs code signing and an independent security review.

## Run or rebuild from Python

```powershell
python -m pip install -r requirements.txt
python main.py
```

For a new Windows build, install `build-requirements.txt` into the Python
environment and run `python build_exe.py`. `PasscodeVault.spec` collects the GUI assets and dependencies into a portable
folder. It never embeds your database or password.

## Data safety and recovery

- Credentials (including website, username and notes) use authenticated Fernet
  encryption with a random-salt Scrypt-derived key. The vault password is not
  stored. Record IDs and update timestamps remain visible.
- SQLite uses DELETE rollback journaling, synchronous=EXTRA, secure deletion,
  transactional mutations and startup integrity checks.
- An OS-released file lock prevents simultaneous instances using the same vault.
- Verified, encrypted SQLite snapshots are atomically installed in
  `.vault.db-backups/latest.db` and `previous.db`. A pre-write backup failure
  prevents the write. A post-commit backup failure is shown as a warning.
- Structural corruption prompts for explicit recovery; the damaged file is kept.
  `PasscodeVault.exe --recover` offers the same recovery path.
- Each snapshot requires the password active when it was made. Recovery can lose
  changes newer than that snapshot. Reset clears the current vault and its local
  snapshots and returns to setup.
- Keep an offline copy on another drive. Local backups cannot protect against
  complete drive failure, malware or a forgotten password. This is not an
  independently audited password manager, and zero crashes/loss cannot be guaranteed.
- Diagnostics record error types and stack locations, never credentials or locals,
  in the rotating `passcode-vault.log` beside the application.

## Built-in diagnostic

Run `PasscodeVault.exe --self-check` for temporary-vault checks of encryption,
updates, locking, snapshots, corruption detection, recovery, reset and the GUI.
The result is `PasscodeVault.check.json`; the real vault is not opened or reset.

## Code

`main.py`/`startup.py` handle launch and recovery; `app.py` coordinates actions;
`vault.py` handles encrypted storage; `storage_safety.py` provides snapshots,
locking and recovery; `paths.py` separates bundled assets from portable data;
`diagnostics.py` sanitizes logs. `ui/` contains screens and reusable controls.

The supplied EXE is a local unsigned build. Its SHA-256 is in `SHA256SUMS.txt`.

## Startup performance

Measured in the build environment: previous one-file EXE 9.8 seconds to a visible
window; fast portable-folder build 3.2 seconds on first launch and 1.9 seconds on
repeat launch. Timing varies by computer and storage. Artwork is pre-rendered,
and cryptographic imports are deferred until authentication where possible;
password derivation strength and data-safety checks remain unchanged.
