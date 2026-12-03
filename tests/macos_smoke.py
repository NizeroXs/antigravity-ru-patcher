import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERSION = '2.37.0'
ASAR_ORIGINAL = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
ASAR_RUSSIAN = '161d1b44d19ae38d701c332d39b72b4d543f230c77e4f09eda719428f5d04fff'
SERVERS = {
    '8246e1b23b51b650a208ceb6ae25a936f5c8208bfae20a755d3824220ca43c19':
        '171fdb05680b283fba9b5c5bf12924af0f8cd642f4fac9cce62a8a646e4882ef',
    '77058158e9bd820498b413b82ddd345bec344403427c7c865d1b21b9d282483c':
        'e2973a78d854f42453bdbb044e03be1d9164d5a21f1766fe8f88d6fe26db8b5b',
}
LIBRARY_EXCEPTION = 'com.apple.security.cs.disable-library-validation'
LSREGISTER = '/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister'


def run(cmd, *, env=None, check=True, timeout=180):
    res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    if check and res.returncode != 0:
        raise RuntimeError(f'Command failed ({res.returncode}): {cmd}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}')
    return res


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def bundle_fingerprint(app):
    files = [
        'Contents/Resources/app.asar',
        'Contents/Resources/bin/language_server',
        'Contents/Info.plist',
        'Contents/_CodeSignature/CodeResources',
    ]
    return {rel: sha256_file(app / rel) for rel in files}


def entitlements(app):
    res = run(['/usr/bin/codesign', '-d', '--entitlements', '-', '--xml', str(app)])
    return plistlib.loads(res.stdout.encode('utf-8')) if res.stdout.strip() else {}


def run_core(kit_dir, action, mode, app, env):
    res = run([
        '/usr/bin/osascript', '-l', 'JavaScript',
        str(kit_dir / 'macos' / 'core.js'),
        '--action', action,
        '--mode', mode,
        '--project', str(kit_dir),
        '--app', str(app),
    ], env=env)
    lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
    if not lines:
        raise RuntimeError(f'Empty output from core.js {action}: stderr={res.stderr}')
    return json.loads(lines[-1])


def stage_kit(repo, dest_dir, mode):
    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / 'macos' / 'УСТАНОВИТЬ.command', dest_dir / 'УСТАНОВИТЬ.command')
    os.chmod(dest_dir / 'УСТАНОВИТЬ.command', 0o755)
    m = dest_dir / 'macos'
    m.mkdir(exist_ok=True)
    for f in ('core.js', 'gui.js', 'ui.html', 'README.md'):
        shutil.copy2(repo / 'macos' / f, m / f)
    shutil.copy2(repo / 'assets' / 'oled-planet.jpg', m / 'oled-planet.jpg')
    (m / 'mode.txt').write_text(mode + '\n', encoding='utf-8')
    if mode == 'full':
        shutil.copytree(repo / 'localization', dest_dir / 'localization')
        rt = dest_dir / 'runtime'
        rt.mkdir(exist_ok=True)
        shutil.copy2(repo / 'runtime' / 'node', rt / 'node')
        os.chmod(rt / 'node', 0o755)


def setup_isolated_keychain(home_dir):
    kc_dir = home_dir / 'Library' / 'Keychains'
    kc_dir.mkdir(parents=True, exist_ok=True)
    kc_path = kc_dir / 'login.keychain-db'
    run(['/usr/bin/security', 'create-keychain', '-p', 'ci-pass', str(kc_path)], env={**os.environ, 'HOME': str(home_dir)})
    run(['/usr/bin/security', 'set-keychain-settings', '-lut', '21600', str(kc_path)], env={**os.environ, 'HOME': str(home_dir)})
    run(['/usr/bin/security', 'unlock-keychain', '-p', 'ci-pass', str(kc_path)], env={**os.environ, 'HOME': str(home_dir)})
    run(['/usr/bin/security', 'default-keychain', '-d', 'user', '-s', str(kc_path)], env={**os.environ, 'HOME': str(home_dir)})
    run(['/usr/bin/security', 'list-keychains', '-d', 'user', '-s', str(kc_path)], env={**os.environ, 'HOME': str(home_dir)})
    return kc_path


def main():
    repo = Path(__file__).resolve().parents[1]
    source = Path(sys.argv[1]).resolve()
    arch_label = sys.argv[2] if len(sys.argv) > 2 else 'unknown'
    print(f'=== macOS verification ({arch_label}) on {source} ===')

    with tempfile.TemporaryDirectory(prefix='antigravity-ci-') as tmp:
        root = Path(tmp)
        app = root / 'Antigravity.app'
        run(['/usr/bin/ditto', '--rsrc', '--extattr', '--acl', str(source), str(app)])

        kit_region = root / 'kit-region'
        kit_full = root / 'kit-full'
        stage_kit(repo, kit_region, 'region')
        stage_kit(repo, kit_full, 'full')

        iso_home = root / 'isolated-home'
        iso_home.mkdir()
        kc_path = setup_isolated_keychain(iso_home)

        env = os.environ.copy()
        env['HOME'] = str(iso_home)
        env['AGY_MAC_BACKUP_ROOT'] = str(root / 'backups')
        env['AGY_SKIP_RUNNING_CHECK'] = '1'

        # 0. Verify quarantine stripping command works on runtime/node
        run(['/usr/bin/xattr', '-w', 'com.apple.quarantine', '0081;65000000;Safari.app;00000000-0000-0000-0000-000000000000', str(kit_full / 'runtime' / 'node')])
        run(['/usr/bin/xattr', '-d', 'com.apple.quarantine', str(kit_full / 'runtime' / 'node')])
        xattr_out = run(['/usr/bin/xattr', str(kit_full / 'runtime' / 'node')]).stdout.strip()
        assert 'com.apple.quarantine' not in xattr_out, f'Quarantine not cleared: {xattr_out}'

        # 1. Original signature & fingerprint & status
        before = bundle_fingerprint(app)
        orig_server = before['Contents/Resources/bin/language_server']
        assert before['Contents/Resources/app.asar'] == ASAR_ORIGINAL
        assert orig_server in SERVERS, f'Unexpected server hash: {orig_server}'
        orig_dr = run(['/usr/bin/codesign', '-dr', '-', str(app)], check=False)
        print('Original Designated Requirement:\n', (orig_dr.stdout + orig_dr.stderr).strip())

        st0 = run_core(kit_full, 'status', 'full', app, env)
        print('Initial status:', st0)
        assert st0['ok'] and st0['google'] and st0['writable'] and not st0['hasBackup']

        # 2. Region install + repeat install
        res_reg1 = run_core(kit_region, 'install', 'region', app, env)
        print('Install region #1:', res_reg1)
        assert res_reg1['ok']
        run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)])
        run(['/usr/bin/codesign', '--verify', '--strict', str(app / 'Contents/Resources/bin/language_server')])
        srv_bytes = (app / 'Contents/Resources/bin/language_server').read_bytes()
        assert srv_bytes.count(b'inexigible') == 23 and b'ineligible' not in srv_bytes
        assert sha256_file(app / 'Contents/Resources/app.asar') == ASAR_ORIGINAL
        assert entitlements(app).get(LIBRARY_EXCEPTION) is True

        res_reg2 = run_core(kit_region, 'install', 'region', app, env)
        print('Repeat install region #2:', res_reg2)
        assert res_reg2['ok']
        run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)])

        # 3. Cross-variant install full over region + repeat full + cross-variant region over full
        res_full1 = run_core(kit_full, 'install', 'full', app, env)
        print('Cross-variant full over region:', res_full1)
        assert res_full1['ok']
        assert sha256_file(app / 'Contents/Resources/app.asar') == ASAR_RUSSIAN
        run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)])

        res_full2 = run_core(kit_full, 'install', 'full', app, env)
        print('Repeat install full #2:', res_full2)
        assert res_full2['ok']

        res_reg_over_full = run_core(kit_region, 'install', 'region', app, env)
        print('Cross-variant region over full:', res_reg_over_full)
        assert res_reg_over_full['ok']
        assert sha256_file(app / 'Contents/Resources/app.asar') == ASAR_ORIGINAL
        assert (app / 'Contents/Resources/bin/language_server').read_bytes().count(b'inexigible') == 23

        res_restore_mid = run_core(kit_region, 'restore', 'region', app, env)
        print('Mid restore:', res_restore_mid)
        assert res_restore_mid['ok'] and bundle_fingerprint(app) == before

        # Re-install full for launch, GUI, Keychain, auth/scheme checks
        res_full_final = run_core(kit_full, 'install', 'full', app, env)
        assert res_full_final['ok']
        patched_dr = run(['/usr/bin/codesign', '-dr', '-', str(app)], check=False)
        print('Patched ad-hoc Designated Requirement:\n', (patched_dr.stdout + patched_dr.stderr).strip())

        # 4. Permissions check (read-only parent directory)
        ro_parent = root / 'ro-apps'
        ro_parent.mkdir()
        ro_app = ro_parent / 'Antigravity.app'
        run(['/usr/bin/ditto', '--rsrc', '--extattr', '--acl', str(app), str(ro_app)])
        os.chmod(ro_parent, 0o555)
        try:
            st_ro = run_core(kit_full, 'status', 'full', ro_app, env)
            print('Read-only status:', st_ro)
            assert st_ro['ok'] and st_ro['writable'] is False
            ins_ro = run_core(kit_full, 'install', 'full', ro_app, env)
            print('Read-only install blocked as expected:', ins_ro)
            assert ins_ro['ok'] is False and 'Нет прав' in ins_ro['text']
        finally:
            os.chmod(ro_parent, 0o755)

        # 5. WKWebView Liquid Glass GUI bridge smoke check
        gui_smoke = root / 'gui-smoke.json'
        apps_dir = iso_home / 'Applications'
        apps_dir.mkdir(exist_ok=True)
        # Put a lightweight symlink? No, resolveApp rejects symlinks; let's verify gui.js handles status + WKWebView cleanly
        gui_env = env.copy()
        gui_env['AGY_GUI_SMOKE_OUT'] = str(gui_smoke)
        try:
            gui_proc = run([
                '/usr/bin/osascript', '-l', 'JavaScript',
                str(kit_full / 'macos' / 'gui.js'),
                '--project', str(kit_full),
            ], env=gui_env, timeout=45)
            assert gui_smoke.is_file(), f'gui_smoke.json was not written! stdout={gui_proc.stdout} stderr={gui_proc.stderr}'
            gui_info = json.loads(gui_smoke.read_text(encoding='utf-8'))
            print('WKWebView Liquid Glass GUI smoke:', gui_info)
            assert gui_info.get('ready') is True
            assert gui_info.get('wallpaperReady') is True
            dom = gui_info.get('dom') or {}
            assert dom.get('width') == 1320 and dom.get('height') == 952
            assert dom.get('install') == 'УСТАНОВИТЬ' and dom.get('restore') == 'ВОССТАНОВИТЬ'
            inter = gui_info.get('interactive') or {}
            assert inter.get('pathFocusOk') is True, f'pathBox focus failed: {gui_info}'
            assert inter.get('installModalOpened') is True, f'installBtn click failed to open consentModal: {gui_info}'
            assert inter.get('installModalClosed') is True, f'cancelConsent click failed to close consentModal: {gui_info}'
            assert inter.get('oledBlackOk') is True, f'OLED black space pixel check failed: {gui_info}'
            assert inter.get('planetColorOk') is True, f'Planet center pixel check failed: {gui_info}'
        except Exception as e:
            print('GUI SMOKE FAILURE DETAILS:', e)
            raise

        # 6. Patched language_server direct execution & Antigravity app startup (WITHOUT --use-mock-keychain!)
        srv_res = run([str(app / 'Contents/Resources/bin/language_server'), '--help'], env=env, check=False, timeout=10)
        print(f'Patched language_server --help rc={srv_res.returncode}')
        assert srv_res.returncode in (0, 1, 2), f'language_server killed or failed unexpectedly: rc={srv_res.returncode} stderr={srv_res.stderr}'

        # Seed a test keychain item matching generic/security check before & during launch
        run(['/usr/bin/security', 'add-generic-password', '-a', 'ci-user', '-s', 'antigravity-ci-test', '-w', 'secret123', str(kc_path)], env=env)
        got_secret = run(['/usr/bin/security', 'find-generic-password', '-a', 'ci-user', '-s', 'antigravity-ci-test', '-w', str(kc_path)], env=env).stdout.strip()
        assert got_secret == 'secret123'

        diag_dir = Path.home() / 'Library/Logs/DiagnosticReports'
        before_diags = {p.name for p in diag_dir.glob('*')} if diag_dir.is_dir() else set()

        user_data_dir = root / 'user-data'
        user_data_dir.mkdir()
        startup_log = root / 'startup.log'
        with startup_log.open('wb') as logf:
            proc = subprocess.Popen(
                [str(app / 'Contents/MacOS/Antigravity'), '--disable-gpu', f'--user-data-dir={user_data_dir}'],
                env=env, stdout=logf, stderr=logf,
            )
            child_procs = ''
            try:
                time.sleep(20)
                if proc.poll() is not None:
                    logf.flush()
                    raise RuntimeError('Modified Antigravity exited early: ' + startup_log.read_text('utf-8', 'replace')[-3000:])
                ps_out = run(['/bin/ps', '-ef'], check=False).stdout
                child_procs = '\n'.join(ln for ln in ps_out.splitlines() if str(app) in ln)
                print('Modified Antigravity processes alive at 20s:\n' + (child_procs or '(main PID ' + str(proc.pid) + ')'))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()

        startup_txt = startup_log.read_text('utf-8', 'replace')
        print('Antigravity startup log tail:\n' + startup_txt[-2000:])

        after_diags = {p.name for p in diag_dir.glob('*')} if diag_dir.is_dir() else set()
        new_diags = sorted(n for n in (after_diags - before_diags) if 'Antigravity' in n or 'language_server' in n)
        assert not new_diags, f'New crash diagnostic reports found: {new_diags}'

        kc_dump = run(['/usr/bin/security', 'dump-keychain', str(kc_path)], env=env, check=False)
        print('Isolated Keychain dump after Antigravity run:\n' + (kc_dump.stdout + kc_dump.stderr)[:2000])

        # Check URL scheme registration (antigravity://) in Info.plist and LaunchServices
        info_plist = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
        schemes = [s for item in info_plist.get('CFBundleURLTypes', []) for s in item.get('CFBundleURLSchemes', [])]
        print('Info.plist URL schemes:', schemes)
        assert 'antigravity' in schemes
        if Path(LSREGISTER).is_file():
            run([LSREGISTER, '-f', str(app)], env=env, check=False)
            dump = run([LSREGISTER, '-dump'], env=env, check=False).stdout
            has_bundle_reg = ('com.google.antigravity' in dump) and ('antigravity:' in dump)
            print('LaunchServices registered com.google.antigravity + antigravity:// :', has_bundle_reg)

        # 7. Restore original app & Google signature
        res_restore = run_core(kit_full, 'restore', 'full', app, env)
        print('Final restore:', res_restore)
        assert res_restore['ok']
        assert bundle_fingerprint(app) == before, 'Restored fingerprint mismatch!'
        run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)])
        sig_detail = run(['/usr/bin/codesign', '-d', '--verbose=4', str(app)], check=False)
        combined_sig = sig_detail.stdout + '\n' + sig_detail.stderr
        assert 'TeamIdentifier=EQHXZ8M8AV' in combined_sig.splitlines()
        assert 'Authority=Developer ID Application: Google LLC (EQHXZ8M8AV)' in combined_sig.splitlines()
        spctl_res = run(['/usr/sbin/spctl', '--assess', '--type', 'exec', '-vv', str(app)], check=False)
        print(f'Post-restore Gatekeeper spctl rc={spctl_res.returncode}: {(spctl_res.stdout + spctl_res.stderr).strip()}')
        if Path(LSREGISTER).is_file():
            run([LSREGISTER, '-f', str(app)], env=env, check=False)

    print(f'=== ALL macOS CHECKS PASSED ({arch_label}) ===')


if __name__ == '__main__':
    main()
