"""Local diagnostics: stack locations and error types, never passwords or locals."""
import logging
from logging.handlers import RotatingFileHandler
import traceback
from paths import APP_DIR

log = logging.getLogger('passcode_vault')


def configure_logging():
    if log.handlers:
        return
    log.setLevel(logging.INFO)
    try:
        handler = RotatingFileHandler(APP_DIR/'passcode-vault.log', maxBytes=512_000, backupCount=2, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        log.addHandler(handler)
    except OSError:
        log.addHandler(logging.NullHandler())


def record_error(context, error, trace=None):
    configure_logging()
    locations = ' > '.join(f'{frame.filename}:{frame.lineno}:{frame.name}'
                           for frame in traceback.extract_tb(trace or error.__traceback__))
    log.error('%s [%s] %s', context, type(error).__name__, locations)
