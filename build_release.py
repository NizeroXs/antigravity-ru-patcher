from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import shutil

ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist'
RELEASES = DIST / 'releases'
RELEASES.mkdir(parents=True, exist_ok=True)
NODE_ROOT = ROOT.parent / 'work' / 'node-runtimes'


def zipfile_info(name, executable):
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    return info


def archive(source, destination, executable_names=()):
    exec_set = set(executable_names)
    with ZipFile(destination, 'w', ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(source.rglob('*')):
            if not path.is_file():
                continue
            if '__pycache__' in path.parts or path.name == '.DS_Store':
                continue
            name = path.relative_to(source).as_posix()
            info = zipfile_info(name, name in exec_set)
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=5)


def copy_localization(dest_dir):
    loc_src = ROOT / 'localization'
    if not (loc_src / 'node_modules' / 'acorn').is_dir():
        raise RuntimeError('Missing localization/node_modules/acorn. Run `npm ci --prefix localization` first.')
    shutil.copytree(
        loc_src,
        dest_dir / 'localization',
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns('__pycache__', 'backups', '*.tmp'),
    )


def reset_stage(name):
    stage = DIST / name
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)
    return stage


def write_utf8_bom_crlf(path, text):
    normalized = text.replace('\r\n', '\n').replace('\n', '\r\n')
    path.write_bytes(b'\xef\xbb\xbf' + normalized.encode('utf-8'))


def copy_with_crlf(src, dst, *, bom=False):
    raw = src.read_bytes().decode('utf-8-sig')
    normalized = raw.replace('\r\n', '\n').replace('\n', '\r\n')
    prefix = b'\xef\xbb\xbf' if bom else b''
    dst.write_bytes(prefix + normalized.encode('utf-8'))


def copy_with_lf(src, dst):
    raw = src.read_bytes().decode('utf-8-sig')
    normalized = raw.replace('\r\n', '\n')
    dst.write_bytes(normalized.encode('utf-8'))


def build_windows():
    win_readme = (
        'ПРОЧИТАЙ МЕНЯ!\n\n'
        '1. ЗАКРОЙ ANTIGRAVITY!\n'
        '2. ДВАЖДЫ НАЖМИ «УСТАНОВИТЬ.VBS»!\n'
        '3. ЕСЛИ ПАПКА НЕ НАЙДЕНА АВТОМАТИЧЕСКИ, НАЖМИ «ВЫБРАТЬ…» И УКАЖИ ПАПКУ ANTIGRAVITY!\n'
        '4. НАЖМИ «УСТАНОВИТЬ» И ДОЖДИСЬ СООБЩЕНИЯ «ГОТОВО»!\n\n'
        'ЧТОБЫ ВЕРНУТЬ ОРИГИНАЛ, ЗАПУСТИ «УСТАНОВИТЬ.VBS» СНОВА И НАЖМИ «ВОССТАНОВИТЬ»!\n'
        'ЭТОТ КОМПЛЕКТ ПРЕДНАЗНАЧЕН ДЛЯ ANTIGRAVITY 2.37.0 И WINDOWS 10 И 11 X64!\n\n'
        'ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ИЗ РОССИИ И БЕЛАРУСИ ОБЫЧНО НУЖЕН РАБОЧИЙ VPN!\n'
        'УСПЕШНЫЙ ВХОД ЗАВИСИТ ОТ GOOGLE И НЕ ГАРАНТИРОВАН!\n'
    )
    for mode in ('region', 'full'):
        suffix = 'Patch-RU' if mode == 'full' else 'Patch'
        name = f'Antigravity-{suffix}-2.37.0-Windows-x64'
        stage = reset_stage(name)
        shutil.copy2(ROOT / 'LICENSE', stage / 'LICENSE.txt')
        copy_with_crlf(ROOT / 'installer' / 'Install.ps1', stage / 'Install.ps1', bom=True)
        copy_with_crlf(ROOT / 'installer' / 'УСТАНОВИТЬ.vbs', stage / 'УСТАНОВИТЬ.vbs', bom=False)
        write_utf8_bom_crlf(stage / 'ПРОЧИТАЙ МЕНЯ!.txt', win_readme)
        if mode == 'full':
            copy_localization(stage)
            runtime = stage / 'runtime'
            runtime.mkdir(exist_ok=True)
            node_exe = NODE_ROOT / 'node-win-x64.exe'
            if not node_exe.is_file():
                raise RuntimeError(f'Missing Windows Node binary: {node_exe}')
            shutil.copy2(node_exe, runtime / 'node.exe')
            shutil.copy2(ROOT / 'licenses' / 'NODE-LICENSE.txt', runtime / 'LICENSE.txt')
        archive(stage, RELEASES / f'{name}.zip')


def build_linux():
    linux_readme = (
        'ЗАКРОЙТЕ ANTIGRAVITY!\n'
        'РАСПАКУЙТЕ АРХИВ И ЗАПУСТИТЕ УСТАНОВИТЬ.sh!\n'
        'ПРИ НЕОБХОДИМОСТИ РАЗРЕШИТЕ ЗАПУСК ФАЙЛА В ЕГО СВОЙСТВАХ ИЛИ CHMOD +X УСТАНОВИТЬ.sh!\n'
        'В ОКНЕ ПРОВЕРЬТЕ ПУТЬ И НАЖМИТЕ «УСТАНОВИТЬ» (ИЛИ «ВЫБРАТЬ…»)!\n'
        'ДЛЯ ОТКАТА ЗАПУСТИТЕ УСТАНОВИТЬ.sh СНОВА И НАЖМИТЕ «ВОССТАНОВИТЬ»!\n'
        'ДЛЯ РОССИИ И БЕЛАРУСИ ОБЫЧНО НУЖЕН VPN! ДОСТУП НЕ ГАРАНТИРОВАН!\n'
        'НУЖЕН PYTHON 3 С TKINTER (PYTHON3-TK) И ПРАВО ЗАПИСИ В ПАПКУ ПРИЛОЖЕНИЯ!\n'
    )
    assets_src = ROOT / 'linux' / 'assets'
    if not (assets_src / '1x').is_dir() or not (assets_src / '2x').is_dir():
        raise RuntimeError('Missing linux/assets/1x or 2x. Run `python linux/glass.py` first.')

    for arch in ('x64', 'arm64'):
        for mode in ('region', 'full'):
            suffix = 'Patch-RU' if mode == 'full' else 'Patch'
            name = f'Antigravity-{suffix}-2.37.0-Linux-{arch}'
            stage = reset_stage(name)
            shutil.copy2(ROOT / 'LICENSE', stage / 'LICENSE.txt')
            for filename in ('installer.py', 'glass.py', 'УСТАНОВИТЬ.sh'):
                copy_with_lf(ROOT / 'linux' / filename, stage / filename)
            shutil.copytree(assets_src, stage / 'assets', dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
            copy_with_lf(ROOT / 'linux' / ('mode.' + mode), stage / 'mode.txt')
            (stage / 'ПРОЧИТАЙ МЕНЯ!.txt').write_bytes(linux_readme.encode('utf-8'))
            exec_names = {'УСТАНОВИТЬ.sh', 'installer.py', 'glass.py'}
            if mode == 'full':
                copy_localization(stage)
                runtime = stage / 'runtime'
                runtime.mkdir(exist_ok=True)
                node_bin = NODE_ROOT / ('node-linux-' + arch)
                if not node_bin.is_file():
                    raise RuntimeError(f'Missing Linux Node binary: {node_bin}')
                shutil.copy2(node_bin, runtime / 'node')
                shutil.copy2(ROOT / 'licenses' / 'NODE-LICENSE.txt', runtime / 'LICENSE.txt')
                exec_names.add('runtime/node')
            archive(stage, RELEASES / f'{name}.zip', exec_names)


def build_macos():
    mac_readme = (
        'ЭКСПЕРИМЕНТАЛЬНЫЙ УСТАНОВЩИК ДЛЯ ANTIGRAVITY 2.37.0!\n'
        'ЗАКРОЙТЕ ANTIGRAVITY! РАСПАКУЙТЕ АРХИВ И ОТКРОЙТЕ УСТАНОВИТЬ.command!\n'
        'ЕСЛИ GATEKEEPER БЛОКИРУЕТ ЗАПУСК, НАЖМИТЕ ПРАВОЙ КНОПКОЙ ПО УСТАНОВИТЬ.command -> ОТКРЫТЬ ИЛИ XATTR -DR COM.APPLE.QUARANTINE .\n'
        'PYTHON 3 НЕ ТРЕБУЕТСЯ! В ОКНЕ НАЖМИТЕ «УСТАНОВИТЬ» И ПОДТВЕРДИТЕ ИЗМЕНЕНИЕ ПОДПИСИ!\n'
        'ИЗМЕНЯЕТСЯ ПОДПИСЬ GOOGLE НА AD-HOC И ДОБАВЛЯЕТСЯ ИСКЛЮЧЕНИЕ LIBRARY VALIDATION!\n'
        'ИНТЕРАКТИВНЫЙ ВХОД С АККАУНТОМ GOOGLE НЕ ПРОВЕРЯЛСЯ; KEYCHAIN МОЖЕТ ЗАПРАШИВАТЬ ДОСТУП!\n'
        'ОТКАТ ДОСТУПЕН КНОПКОЙ «ВОССТАНОВИТЬ» В ЭТОМ ЖЕ УСТАНОВЩИКЕ!\n'
    )
    for arch in ('x64', 'arm64'):
        for mode in ('region', 'full'):
            suffix = 'Patch-RU' if mode == 'full' else 'Patch'
            name = f'Antigravity-{suffix}-2.37.0-macOS-{arch}-EXPERIMENTAL'
            stage = reset_stage(name)
            macos = stage / 'macos'
            macos.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / 'LICENSE', stage / 'LICENSE.txt')
            for filename in ('core.js', 'gui.js', 'ui.html', 'README.md'):
                copy_with_lf(ROOT / 'macos' / filename, macos / filename)
            (macos / 'mode.txt').write_bytes((mode + '\n').encode('utf-8'))
            copy_with_lf(ROOT / 'macos' / 'УСТАНОВИТЬ.command', stage / 'УСТАНОВИТЬ.command')
            (stage / 'ПРОЧИТАЙ МЕНЯ!.txt').write_bytes(mac_readme.encode('utf-8'))
            exec_names = {'УСТАНОВИТЬ.command', 'macos/core.js', 'macos/gui.js'}
            if mode == 'full':
                copy_localization(stage)
                runtime = stage / 'runtime'
                runtime.mkdir(exist_ok=True)
                node_bin = NODE_ROOT / ('node-darwin-' + arch)
                if not node_bin.is_file():
                    raise RuntimeError(f'Missing macOS Node binary: {node_bin}')
                shutil.copy2(node_bin, runtime / 'node')
                shutil.copy2(ROOT / 'licenses' / 'NODE-LICENSE.txt', runtime / 'LICENSE.txt')
                exec_names.add('runtime/node')
            archive(stage, RELEASES / f'{name}.zip', exec_names)


def write_sha256sums():
    zips = sorted(RELEASES.glob('*.zip'), key=lambda p: p.name)
    lines = []
    for p in zips:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f'{h}  {p.name}\n')
    (RELEASES / 'SHA256SUMS.txt').write_bytes(''.join(lines).encode('utf-8'))


def main():
    for old_zip in RELEASES.glob('*.zip'):
        old_zip.unlink()
    build_windows()
    build_linux()
    build_macos()
    write_sha256sums()
    print('Release files built in', RELEASES)


if __name__ == '__main__':
    main()
