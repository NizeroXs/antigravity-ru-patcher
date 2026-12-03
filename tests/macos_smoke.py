import importlib.util
import os
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location('installer', repo / 'macos' / 'installer.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory(prefix='antigravity-ci-') as name:
    root = Path(name)
    app = root / 'Antigravity.app'
    module.ditto(source, app)
    module.BACKUP_ROOT = root / 'backups'
    module.dialog = lambda *args, **kwargs: 'Продолжить'
    module.require_stopped = lambda: None
    before = module.bundle_fingerprint(app)
    module.install(app, True)
    module.verify(app)
    module.restore(app)
    assert module.bundle_fingerprint(app) == before
    module.inspect_original(app)
    print('macOS signed bundle install and restore passed')
