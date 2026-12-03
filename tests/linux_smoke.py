import importlib.util
import os
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location('installer', repo / 'linux' / 'installer.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory(prefix='antigravity-ci-') as name:
    root = Path(name)
    app = root / 'app'
    (app / 'resources' / 'bin').mkdir(parents=True)
    shutil.copy2(source / 'resources/app.asar', app / 'resources/app.asar')
    shutil.copy2(source / 'resources/bin/language_server', app / 'resources/bin/language_server')
    package = root / 'package'
    package.mkdir()
    shutil.copytree(repo / 'localization', package / 'localization')
    (package / 'runtime').mkdir()
    os.symlink(shutil.which('node'), package / 'runtime/node')
    module.PACKAGE = package
    module.BACKUPS = root / 'backups'
    original_server = module.sha256((app / 'resources/bin/language_server').read_bytes())
    assert original_server in [pair[0] for pair in module.BUILDS.values()]
    module.apply_or_restore(app, 'region', False)
    module.apply_or_restore(app, 'region', False)
    module.apply_or_restore(app, 'region', True)
    module.apply_or_restore(app, 'full', False)
    module.apply_or_restore(app, 'full', False)
    module.apply_or_restore(app, 'full', True)
    assert module.sha256((app / 'resources/app.asar').read_bytes()) == module.ASAR_ORIGINAL
    assert module.sha256((app / 'resources/bin/language_server').read_bytes()) == original_server
    print('Linux install, repeat, restore and translation passed')
