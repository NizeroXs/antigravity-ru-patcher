from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import os
import shutil

ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist'
RELEASES = DIST / 'releases'
RELEASES.mkdir(parents=True, exist_ok=True)
NODE_ROOT = ROOT.parent / 'work' / 'node-runtimes'


def resolve_node_exe():
    env_path = os.environ.get('NODE_WIN_X64_EXE')
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    local_node = NODE_ROOT / 'node-win-x64.exe'
    if local_node.is_file():
        return local_node
    which_node = shutil.which('node')
    if which_node and Path(which_node).is_file():
        return Path(which_node)
    raise RuntimeError(f'Missing Windows x64 Node binary (checked {local_node} and PATH)')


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


def build_windows():
    win_readme = (
        'ПРОЧИТАЙ МЕНЯ!\n\n'
        '1. ЗАКРОЙ ANTIGRAVITY!\n'
        '2. ДВАЖДЫ НАЖМИ «УСТАНОВИТЬ.VBS»!\n'
        '3. ПУТЬ К ANTIGRAVITY ОПРЕДЕЛЯЕТСЯ АВТОМАТИЧЕСКИ; ЕСЛИ ОН НЕ НАЙДЕН, ВЫБЕРИ ПАПКУ ВРУЧНУЮ!\n'
        '4. НАЖМИ «УСТАНОВИТЬ» И ДОЖДИСЬ СООБЩЕНИЯ «ГОТОВО»!\n\n'
        'ЧТОБЫ ВЕРНУТЬ ОРИГИНАЛ, ЗАПУСТИ «УСТАНОВИТЬ.VBS» СНОВА И НАЖМИ «ВОССТАНОВИТЬ»!\n'
        'ЭТОТ КОМПЛЕКТ ПРЕДНАЗНАЧЕН ДЛЯ ANTIGRAVITY 2.37.0 И WINDOWS 10 И 11 X64!\n\n'
        'ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ИЗ РОССИИ И БЕЛАРУСИ ОБЫЧНО НУЖЕН РАБОЧИЙ VPN!\n'
        'УСПЕШНЫЙ ВХОД ЗАВИСИТ ОТ GOOGLE И НЕ ГАРАНТИРОВАН!\n'
    )
    wallpaper = ROOT / 'assets' / 'oled-planet.jpg'
    if not wallpaper.is_file():
        raise RuntimeError(f'Missing wallpaper image: {wallpaper}')
    for mode in ('region', 'full'):
        suffix = 'Patch-RU' if mode == 'full' else 'Patch'
        name = f'Antigravity-{suffix}-2.37.0-Windows-x64'
        stage = reset_stage(name)
        shutil.copy2(ROOT / 'LICENSE', stage / 'LICENSE.txt')
        copy_with_crlf(ROOT / 'installer' / 'Install.ps1', stage / 'Install.ps1', bom=True)
        copy_with_crlf(ROOT / 'installer' / 'УСТАНОВИТЬ.vbs', stage / 'УСТАНОВИТЬ.vbs', bom=False)
        shutil.copy2(wallpaper, stage / 'oled-planet.jpg')
        write_utf8_bom_crlf(stage / 'ПРОЧИТАЙ МЕНЯ!.txt', win_readme)
        if mode == 'full':
            copy_localization(stage)
            runtime = stage / 'runtime'
            runtime.mkdir(exist_ok=True)
            node_exe = resolve_node_exe()
            shutil.copy2(node_exe, runtime / 'node.exe')
            shutil.copy2(ROOT / 'licenses' / 'NODE-LICENSE.txt', runtime / 'LICENSE.txt')
        archive(stage, RELEASES / f'{name}.zip')


def main():
    for old_file in RELEASES.iterdir():
        if old_file.is_file():
            old_file.unlink()
    build_windows()
    print('Release files built in', RELEASES)
    for zip_path in sorted(RELEASES.glob('*.zip'), key=lambda p: p.name):
        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        print(f'{digest}  {zip_path.name} ({zip_path.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
