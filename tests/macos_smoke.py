import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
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
    environment = os.environ.copy()
    environment['HOME'] = str(root / 'isolated-home')
    (root / 'isolated-home').mkdir()
    with (root / 'startup.log').open('wb') as log:
        process = subprocess.Popen([str(app / 'Contents/MacOS/Antigravity'), '--disable-gpu'],
                                   env=environment, stdout=log, stderr=log)
        try:
            time.sleep(20)
            if process.poll() is not None:
                log.flush()
                raise RuntimeError('Modified app exited during startup: ' + (root / 'startup.log').read_text('utf-8', errors='replace')[-3000:])
            print('Modified macOS process remained alive for 20 seconds')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    module.restore(app)
    assert module.bundle_fingerprint(app) == before
    module.inspect_original(app)
    print('macOS signed bundle install and restore passed')
