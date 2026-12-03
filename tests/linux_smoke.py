import ast
import errno
import hashlib
import importlib.util
import json
import os
import py_compile
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
LINUX_DIR = REPO / 'linux'


def load_module(name, path):
    if str(LINUX_DIR) not in sys.path:
        sys.path.insert(0, str(LINUX_DIR))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_fake_asar(version='2.37.0', payload=b'orig-asar-payload'):
    pkg = json.dumps({'version': version}).encode('utf-8')
    meta = json.dumps({'files': {'package.json': {'offset': '0', 'size': str(len(pkg))}}}).encode('utf-8')
    pad = (4 - (len(meta) % 4)) % 4
    meta_padded = meta + (b'\x00' * pad)
    json_len = len(meta)
    pickle_size = 4 + len(meta_padded)
    header_size = pickle_size + 4
    header = struct.pack('<IIII', 4, header_size, pickle_size, json_len) + meta_padded
    return header + pkg + payload


def test_syntax_and_static_contracts():
    for py_file in (LINUX_DIR / 'glass.py', LINUX_DIR / 'installer.py', Path(__file__).resolve()):
        py_compile.compile(str(py_file), doraise=True)

    sh_bytes = (LINUX_DIR / 'УСТАНОВИТЬ.sh').read_bytes()
    assert b'\r\n' not in sh_bytes, 'linux/УСТАНОВИТЬ.sh must use LF line endings'
    sh_text = sh_bytes.decode('utf-8')
    for token in ('DISPLAY', 'WAYLAND_DISPLAY', 'zenity', 'kdialog', 'xmessage', 'printf'):
        assert token in sh_text, f'Missing {token} in УСТАНОВИТЬ.sh'

    inst_src = (LINUX_DIR / 'installer.py').read_text(encoding='utf-8')
    assert 'ВОССТАНОВИТЬ ОРИГИНАЛ' not in inst_src
    for label in ('УСТАНОВИТЬ', 'ВОССТАНОВИТЬ', 'Выбрать…'):
        assert label in inst_src

    # Verify tk.Tk() is instantiated before any messagebox call in main()
    tree = ast.parse(inst_src)
    main_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    tk_line = None
    mb_lines = []
    for node in ast.walk(main_fn):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                if node.func.value.id == 'tk' and node.func.attr == 'Tk':
                    tk_line = node.lineno
                if node.func.value.id == 'messagebox':
                    mb_lines.append(node.lineno)
    assert tk_line is not None and all(line > tk_line for line in mb_lines), (
        f'messagebox called before tk.Tk(): tk={tk_line}, mb={mb_lines}'
    )


def test_glass_assets_and_renderer(glass):
    expected_dims = {
        1: {'backdrop': (700, 520), 'card': (676, 496), 'pathbar_normal': (450, 62), 'btn_install_normal': (296, 80)},
        2: {'backdrop': (1400, 1040), 'card': (1352, 992), 'pathbar_normal': (900, 124), 'btn_install_normal': (592, 160)},
    }
    for scale in (1, 2):
        scale_dir = LINUX_DIR / 'assets' / f'{scale}x'
        for name in glass.ASSET_NAMES:
            p = scale_dir / f'{name}.png'
            assert p.is_file(), f'Missing precomputed glass asset: {p}'
            info = glass.read_png_info(p.read_bytes())
            assert info['bit_depth'] == 8 and info['color_type'] == 6, f'Expected 32-bit RGBA PNG for {p}'
            if name in expected_dims[scale]:
                exp_w, exp_h = expected_dims[scale][name]
                assert (info['width'], info['height']) == (exp_w, exp_h), f'{p}: {(info["width"], info["height"])}'

    # Exercise pure-Python zlib+struct generator directly
    pill_png = glass.render_single_asset('btn_browse_hover', 1)
    pill_info = glass.read_png_info(pill_png)
    assert (pill_info['width'], pill_info['height']) == (134, 66)
    assert pill_info['bit_depth'] == 8 and pill_info['color_type'] == 6


def test_hashes_and_env_resolution(installer):
    assert installer.ASAR_ORIGINAL == '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
    assert installer.ASAR_RUSSIAN == '161d1b44d19ae38d701c332d39b72b4d543f230c77e4f09eda719428f5d04fff'
    assert installer.ASAR_PREVIOUS_RUSSIAN == '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3'
    assert installer.BUILDS['x64'] == (
        '1c572c0fdcf24d5d85d9a9daf97f631ed7265b4b8af3d9702fdf62041cb2369b',
        '5cbd3b903f533644a8ca1eba7b54549cfc9f9294ade4ea3206f9cfeed0394ba1',
    )
    assert installer.BUILDS['arm64'] == (
        'fb69ae2716a7e7e125cb7565a85bcffb5d94354a710464fad115ecf4046089e9',
        '1b22dba33cf648d07717a114903b8c81fc5176d9f772821abae5292c893b6a7b',
    )

    with tempfile.TemporaryDirectory(prefix='agy-env-') as tmp:
        root = Path(tmp)
        user_home = root / 'home_alice'
        fallback_home = root / 'home_root'
        user_home.mkdir()
        fallback_home.mkdir()

        class FakePw:
            def __init__(self, d):
                self.pw_dir = str(d)
                self.pw_uid = 1000
                self.pw_gid = 1000

        fake_pwd = mock.MagicMock()
        fake_pwd.getpwnam.side_effect = lambda u: FakePw(user_home) if u == 'alice' else (_ for _ in ()).throw(KeyError(u))
        fake_pwd.getpwuid.side_effect = lambda uid: FakePw(user_home) if uid == 1000 else (_ for _ in ()).throw(KeyError(uid))

        with mock.patch.object(installer, 'pwd', fake_pwd), mock.patch.object(Path, 'home', return_value=fallback_home):
            with mock.patch.dict(os.environ, {'SUDO_USER': 'alice'}, clear=False):
                os.environ.pop('PKEXEC_UID', None)
                assert installer.invoking_user_home() == user_home
                assert installer.resolve_backups_dir() == user_home / '.local/share/antigravity-ru-patcher/backups' / installer.VERSION

            with mock.patch.dict(os.environ, {'SUDO_USER': 'root', 'PKEXEC_UID': '1000'}, clear=False):
                assert installer.invoking_user_home() == user_home
                assert installer.resolve_backups_dir() == user_home / '.local/share/antigravity-ru-patcher/backups' / installer.VERSION

            # Fallback to Path.home() when an older backup already exists there
            old_bak = fallback_home / '.local/share/antigravity-ru-patcher/backups' / installer.VERSION / 'x64' / 'app.asar.original'
            old_bak.parent.mkdir(parents=True)
            old_bak.write_bytes(b'old-backup')
            with mock.patch.dict(os.environ, {'SUDO_USER': 'alice'}, clear=False):
                found = installer._find_existing_backup(installer.resolve_backups_dir() / 'x64', 'x64', 'app.asar.original')
                assert found == old_bak

        # find_installation() test including shutil.which('antigravity') and bin/ wrapper (.parent.parent)
        which_app = root / 'custom_opt/Antigravity'
        (which_app / 'resources/bin').mkdir(parents=True)
        (which_app / 'resources/bin/language_server').write_bytes(b'bin')
        (which_app / 'bin').mkdir(parents=True)
        fake_exe = which_app / 'antigravity'
        fake_exe.write_bytes(b'exe')
        fake_wrapper = which_app / 'bin/antigravity'
        fake_wrapper.write_bytes(b'sh')
        with mock.patch.object(installer, 'invoking_user_home', return_value=user_home):
            with mock.patch.object(shutil, 'which', return_value=str(fake_exe)):
                assert installer.find_installation() == str(which_app)
            with mock.patch.object(shutil, 'which', return_value=str(fake_wrapper)):
                assert installer.find_installation() == str(which_app)


def test_arch_mismatch_error(installer):
    with tempfile.TemporaryDirectory(prefix='agy-enoexec-') as tmp:
        pkg = Path(tmp) / 'pkg'
        (pkg / 'runtime').mkdir(parents=True)
        (pkg / 'localization').mkdir(parents=True)
        (pkg / 'runtime/node').write_bytes(b'elf')
        (pkg / 'localization/localize.cjs').write_text('// stub', encoding='utf-8')
        orig_pkg = installer.PACKAGE
        installer.PACKAGE = pkg
        try:
            with mock.patch.object(installer.subprocess, 'run', side_effect=OSError(errno.ENOEXEC, 'Exec format error')):
                try:
                    installer.prepare_translation(b'asar')
                    raise AssertionError('Expected RuntimeError on ENOEXEC')
                except RuntimeError as err:
                    msg = str(err).lower()
                    assert 'x64' in msg and 'arm64' in msg, f'Unclear arch error: {err}'
        finally:
            installer.PACKAGE = orig_pkg


def test_cross_variant_synthetic(installer):
    """Test all cross-variant install/restore transitions and ASAR_PREVIOUS_RUSSIAN."""
    orig_server = b'HEADER_' + b'_ineligible_' * 23 + b'_TAIL'
    patched_server = orig_server.replace(b'ineligible', b'inexigible')
    orig_asar = make_fake_asar(installer.VERSION, b'original-ui')
    prev_ru_asar = make_fake_asar(installer.VERSION, b'previous-ru-ui')
    new_ru_asar = make_fake_asar(installer.VERSION, b'latest-ru-ui')

    h_srv_orig = installer.sha256(orig_server)
    h_srv_patch = installer.sha256(patched_server)
    h_asar_orig = installer.sha256(orig_asar)
    h_asar_prev = installer.sha256(prev_ru_asar)
    h_asar_new = installer.sha256(new_ru_asar)

    with tempfile.TemporaryDirectory(prefix='agy-unit-') as tmp:
        root = Path(tmp)
        app = root / 'app'
        (app / 'resources/bin').mkdir(parents=True)
        srv_path = app / 'resources/bin/language_server'
        asar_path = app / 'resources/app.asar'

        def reset_app(server_bytes=orig_server, asar_bytes=orig_asar):
            srv_path.write_bytes(server_bytes)
            asar_path.write_bytes(asar_bytes)

        backups = root / 'backups'
        with mock.patch.object(installer, 'BUILDS', {'x64': (h_srv_orig, h_srv_patch)}), \
             mock.patch.object(installer, 'ASAR_ORIGINAL', h_asar_orig), \
             mock.patch.object(installer, 'ASAR_RUSSIAN', h_asar_new), \
             mock.patch.object(installer, 'ASAR_PREVIOUS_RUSSIAN', h_asar_prev), \
             mock.patch.object(installer, 'ASAR_PATCHED_HASHES', (h_asar_new, h_asar_prev)), \
             mock.patch.object(installer, 'BACKUPS', backups), \
             mock.patch.object(installer, 'reject_running_app', lambda _app: None), \
             mock.patch.object(installer, 'prepare_translation', lambda _orig: new_ru_asar):

            # 1. Cross-variant: region -> full -> restore in region mode (must restore BOTH!)
            reset_app()
            installer.apply_or_restore(app, 'region', False)
            assert installer.sha256(srv_path.read_bytes()) == h_srv_patch
            assert installer.sha256(asar_path.read_bytes()) == h_asar_orig

            installer.apply_or_restore(app, 'full', False)
            assert installer.sha256(srv_path.read_bytes()) == h_srv_patch
            assert installer.sha256(asar_path.read_bytes()) == h_asar_new

            msg = installer.apply_or_restore(app, 'region', True)
            assert installer.sha256(srv_path.read_bytes()) == h_srv_orig
            assert installer.sha256(asar_path.read_bytes()) == h_asar_orig
            assert 'восстановлены' in msg.lower()

            # 2. Cross-variant: region -> restore in full mode (no app.asar.original, must not crash or write backups!)
            shutil.rmtree(backups)
            reset_app()
            installer.apply_or_restore(app, 'region', False)
            assert not (backups / 'x64/app.asar.original').exists()
            installer.apply_or_restore(app, 'full', True)
            assert installer.sha256(srv_path.read_bytes()) == h_srv_orig
            assert installer.sha256(asar_path.read_bytes()) == h_asar_orig
            assert not (backups / 'x64/app.asar.original').exists()

            # 3. Never write .original backups during restore even when backups dir is empty
            shutil.rmtree(backups)
            reset_app()
            installer.apply_or_restore(app, 'full', True)
            assert not list(backups.rglob('*.original'))

            # 4. Region install on already translated full installation preserves app.asar & clarifies status
            shutil.rmtree(backups)
            reset_app()
            installer.apply_or_restore(app, 'full', False)
            msg = installer.apply_or_restore(app, 'region', False)
            assert installer.sha256(asar_path.read_bytes()) == h_asar_new
            assert 'перевод сохранён' in msg.lower()

            # 5. ASAR_PREVIOUS_RUSSIAN upgrade and restore
            shutil.rmtree(backups)
            (backups / 'x64').mkdir(parents=True)
            (backups / 'x64/language_server.original').write_bytes(orig_server)
            (backups / 'x64/app.asar.original').write_bytes(orig_asar)
            reset_app(patched_server, prev_ru_asar)
            installer.apply_or_restore(app, 'full', False)
            assert installer.sha256(asar_path.read_bytes()) == h_asar_new

            reset_app(patched_server, prev_ru_asar)
            installer.apply_or_restore(app, 'region', True)
            assert installer.sha256(srv_path.read_bytes()) == h_srv_orig
            assert installer.sha256(asar_path.read_bytes()) == h_asar_orig


def test_real_antigravity_smoke(installer, source):
    with tempfile.TemporaryDirectory(prefix='antigravity-ci-') as name:
        root = Path(name)
        app = root / 'app'
        (app / 'resources' / 'bin').mkdir(parents=True)
        shutil.copy2(source / 'resources/app.asar', app / 'resources/app.asar')
        shutil.copy2(source / 'resources/bin/language_server', app / 'resources/bin/language_server')
        package = root / 'package'
        package.mkdir()
        shutil.copytree(REPO / 'localization', package / 'localization')
        (package / 'runtime').mkdir()
        os.symlink(shutil.which('node'), package / 'runtime/node')
        orig_pkg = installer.PACKAGE
        orig_bak = installer.BACKUPS
        installer.PACKAGE = package
        installer.BACKUPS = root / 'backups'
        try:
            original_server = installer.sha256((app / 'resources/bin/language_server').read_bytes())
            assert original_server in [pair[0] for pair in installer.BUILDS.values()]

            # Existing install, repeat, restore (region & full)
            installer.apply_or_restore(app, 'region', False)
            installer.apply_or_restore(app, 'region', False)
            installer.apply_or_restore(app, 'region', True)
            assert installer.sha256((app / 'resources/bin/language_server').read_bytes()) == original_server

            installer.apply_or_restore(app, 'full', False)
            installer.apply_or_restore(app, 'full', False)
            assert installer.sha256((app / 'resources/app.asar').read_bytes()) == installer.ASAR_RUSSIAN
            installer.apply_or_restore(app, 'full', True)
            assert installer.sha256((app / 'resources/app.asar').read_bytes()) == installer.ASAR_ORIGINAL
            assert installer.sha256((app / 'resources/bin/language_server').read_bytes()) == original_server

            # Cross-variant: region -> full -> region restore -> verify both restored
            installer.apply_or_restore(app, 'region', False)
            installer.apply_or_restore(app, 'full', False)
            installer.apply_or_restore(app, 'region', True)
            assert installer.sha256((app / 'resources/app.asar').read_bytes()) == installer.ASAR_ORIGINAL
            assert installer.sha256((app / 'resources/bin/language_server').read_bytes()) == original_server

            # Cross-variant: region -> full restore (no app.asar.original)
            shutil.rmtree(installer.BACKUPS)
            installer.apply_or_restore(app, 'region', False)
            installer.apply_or_restore(app, 'full', True)
            assert installer.sha256((app / 'resources/app.asar').read_bytes()) == installer.ASAR_ORIGINAL
            assert installer.sha256((app / 'resources/bin/language_server').read_bytes()) == original_server
        finally:
            installer.PACKAGE = orig_pkg
            installer.BACKUPS = orig_bak


def test_tkinter_ui_and_nonblocking(installer, glass):
    has_display = bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') or sys.platform == 'win32')
    if not has_display:
        print('Skipping live Tkinter UI test (no DISPLAY/WAYLAND_DISPLAY)')
        return

    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    try:
        t0 = time.perf_counter()
        ui = installer.InstallerUI(root, 'full', show_dialogs=False)
        ui_ms = (time.perf_counter() - t0) * 1000.0
        assert ui.assets.source == 'disk', f'Expected fast disk assets, got {ui.assets.source}'
        assert ui_ms < 2500.0, f'UI initialization unexpectedly slow: {ui_ms:.1f} ms'

        ui.path_var.set('/tmp/mock-antigravity')
        root.update()

        ticks = []
        root.after(15, lambda: ticks.append('tick1'))
        root.after(45, lambda: ticks.append('tick2'))

        # Verify @2x asset loading and procedural base64 PhotoImage fallback
        assets_2x = glass.load_glass_assets(root, scale=2)
        assert assets_2x.source == 'disk' and assets_2x.scale == 2
        fallback_assets = glass.GlassAssets(1, {}, 'generated', root, Path('/nonexistent-assets-dir'))
        assert fallback_assets.get('btn_browse_normal') is not None

        # Verify canvas button hit routing (center over text, outer edge, shadow margin miss, and cursor states)
        ev = lambda x, y: type('E', (), {'x': x, 'y': y})()
        clicked = []
        orig_cmd = ui.install_btn.command
        ui.install_btn.command = lambda: clicked.append('install')
        ui._on_canvas_motion(ev(ui.install_btn.cx, ui.install_btn.cy))
        assert ui.install_btn.hovered is True
        assert ui.canvas.cget('cursor') == 'hand2'
        # Click directly on the text label (must NOT be dropped when txt_id shifts!)
        ui._on_canvas_press(ev(ui.install_btn.cx, ui.install_btn.cy))
        assert ui.install_btn.pressed is True
        ui._on_canvas_release(ev(ui.install_btn.cx + 15, ui.install_btn.cy))
        assert clicked == ['install'], f'Click over pill button dropped: {clicked}'
        # Shadow margin outside unpadded button rect must not trigger click
        ui._on_canvas_press(ev(ui.install_btn.x - 4, ui.install_btn.cy))
        ui._on_canvas_release(ev(ui.install_btn.x - 4, ui.install_btn.cy))
        assert len(clicked) == 1
        ui.install_btn.command = orig_cmd

        def slow_worker(path, mode, restore, progress_callback=None):
            if progress_callback:
                progress_callback('Тестовая сборка…')
            time.sleep(0.35)
            return 'Тест успешно завершён.'

        t_start = time.perf_counter()
        thread = ui.start_action(False, worker_fn=slow_worker)
        dispatch_ms = (time.perf_counter() - t_start) * 1000.0
        assert dispatch_ms < 150.0, f'start_action blocked UI thread for {dispatch_ms:.1f} ms'
        assert ui.busy is True
        assert ui.canvas.cget('cursor') == 'watch'

        deadline = time.perf_counter() + 5.0
        while ui.busy and time.perf_counter() < deadline:
            root.update()
            time.sleep(0.01)
        thread.join(timeout=2.0)
        root.update()

        assert ui.busy is False
        assert ui.canvas.cget('cursor') == ''
        assert 'tick1' in ticks and 'tick2' in ticks, 'Tk event loop stalled during background thread'
        status_shown = ui.canvas.itemcget(ui.status_text_id, 'text')
        assert status_shown == 'Тест успешно завершён.', f'Unexpected UI status: {status_shown}'
        print(f'Tkinter Liquid Glass UI & non-blocking thread test passed (init={ui_ms:.1f} ms)')
    finally:
        root.destroy()


def main():
    test_syntax_and_static_contracts()
    glass = load_module('glass', LINUX_DIR / 'glass.py')
    installer = load_module('installer', LINUX_DIR / 'installer.py')
    test_glass_assets_and_renderer(glass)
    test_hashes_and_env_resolution(installer)
    test_arch_mismatch_error(installer)
    test_cross_variant_synthetic(installer)
    test_tkinter_ui_and_nonblocking(installer, glass)

    if len(sys.argv) > 1:
        source = Path(sys.argv[1]).resolve()
        test_real_antigravity_smoke(installer, source)

    print('Linux install, repeat, cross-variant restore, UI and translation checks passed')


if __name__ == '__main__':
    main()
