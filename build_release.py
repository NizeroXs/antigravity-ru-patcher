from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os
import shutil

root = Path(__file__).resolve().parent
dist = root / 'dist'
releases = dist / 'releases'
releases.mkdir(parents=True, exist_ok=True)
node_root = root.parent / 'work' / 'node-runtimes'

def archive(source, destination, executable_names=()):
    with ZipFile(destination, 'w', ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(source.rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            name = path.relative_to(source).as_posix()
            info = zipfile_info(name, name in executable_names)
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=5)

def zipfile_info(name, executable):
    from zipfile import ZipInfo
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    return info

for folder in ('Antigravity-Patch-2.37.0-Windows-x64', 'Antigravity-Patch-RU-2.37.0-Windows-x64'):
    shutil.copy2(root / 'LICENSE', dist / folder / 'LICENSE.txt')
    archive(dist / folder, releases / (folder + '.zip'))

for arch in ('x64', 'arm64'):
    for mode in ('region', 'full'):
        suffix = 'Patch-RU' if mode == 'full' else 'Patch'
        name = f'Antigravity-{suffix}-2.37.0-Linux-{arch}'
        stage = dist / name
        stage.mkdir(exist_ok=True)
        shutil.copy2(root / 'LICENSE', stage / 'LICENSE.txt')
        for filename in ('installer.py', 'УСТАНОВИТЬ.sh'):
            shutil.copy2(root / 'linux' / filename, stage / filename)
        shutil.copy2(root / 'linux' / ('mode.' + mode), stage / 'mode.txt')
        (stage / 'ПРОЧИТАЙ МЕНЯ!.txt').write_text(
            'ЗАКРОЙТЕ ANTIGRAVITY!\nРАСПАКУЙТЕ АРХИВ И ЗАПУСТИТЕ УСТАНОВИТЬ.sh!\n'
            'ПРИ НЕОБХОДИМОСТИ РАЗРЕШИТЕ ЗАПУСК ФАЙЛА В ЕГО СВОЙСТВАХ!\n'
            'В ОКНЕ ВЫБЕРИТЕ ПАПКУ ANTIGRAVITY И НАЖМИТЕ «УСТАНОВИТЬ»!\n'
            'ДЛЯ РОССИИ И БЕЛАРУСИ ОБЫЧНО НУЖЕН VPN! ДОСТУП НЕ ГАРАНТИРОВАН!\n'
            'НУЖЕН PYTHON 3 С TKINTER И ПРАВО ЗАПИСИ В ПАПКУ ПРИЛОЖЕНИЯ!\n', encoding='utf-8')
        if mode == 'full':
            shutil.copytree(root / 'localization', stage / 'localization', dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns('__pycache__'))
            runtime = stage / 'runtime'
            runtime.mkdir(exist_ok=True)
            shutil.copy2(node_root / ('node-linux-' + arch), runtime / 'node')
            shutil.copy2(root / 'licenses/NODE-LICENSE.txt', runtime / 'LICENSE.txt')
        archive(stage, releases / (name + '.zip'), {'УСТАНОВИТЬ.sh', 'runtime/node'})

for arch in ('x64', 'arm64'):
    for mode in ('region', 'full'):
        suffix = 'Patch-RU' if mode == 'full' else 'Patch'
        name = f'Antigravity-{suffix}-2.37.0-macOS-{arch}-EXPERIMENTAL'
        stage = dist / name
        macos = stage / 'macos'
        macos.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / 'LICENSE', stage / 'LICENSE.txt')
        shutil.copy2(root / 'macos/installer.py', macos / 'installer.py')
        shutil.copy2(root / 'macos/README.md', macos / 'README.md')
        (macos / 'mode.txt').write_text(mode + '\n', encoding='utf-8')
        (stage / 'УСТАНОВИТЬ.command').write_text(
            '#!/bin/zsh\nset -eu\ncd -- "${0:A:h}/macos"\n'
            'if ! command -v python3 >/dev/null 2>&1; then\n'
            '  /usr/bin/osascript -e \'display dialog "Для установщика нужен Python 3." buttons {"Закрыть"} default button 1\'\n'
            '  exit 1\nfi\nexec python3 ./installer.py\n', encoding='utf-8')
        (stage / 'ПРОЧИТАЙ МЕНЯ!.txt').write_text(
            'ЭКСПЕРИМЕНТАЛЬНЫЙ УСТАНОВЩИК ДЛЯ ANTIGRAVITY 2.37.0!\n'
            'ЗАКРОЙТЕ ANTIGRAVITY! РАСПАКУЙТЕ АРХИВ И ОТКРОЙТЕ УСТАНОВИТЬ.command!\n'
            'ВЫБЕРИТЕ «УСТАНОВИТЬ» И ПРОЧТИТЕ ПРЕДУПРЕЖДЕНИЕ В ОКНЕ!\n'
            'ИЗМЕНЯЕТСЯ ПОДПИСЬ ПРИЛОЖЕНИЯ И ОСЛАБЛЯЕТСЯ LIBRARY VALIDATION!\n'
            'РЕАЛЬНЫЙ ВХОД, KEYCHAIN И ЗАПУСК ПРОГРАММЫ НЕ ПРОВЕРЕНЫ!\n'
            'ОТКАТ ДОСТУПЕН ЧЕРЕЗ ЭТОТ ЖЕ УСТАНОВЩИК! НУЖЕН PYTHON 3!\n', encoding='utf-8')
        if mode == 'full':
            shutil.copytree(root / 'localization', stage / 'localization', dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns('__pycache__'))
            runtime = stage / 'runtime'
            runtime.mkdir(exist_ok=True)
            shutil.copy2(node_root / ('node-darwin-' + arch), runtime / 'node')
            shutil.copy2(root / 'licenses/NODE-LICENSE.txt', runtime / 'LICENSE.txt')
        archive(stage, releases / (name + '.zip'), {'УСТАНОВИТЬ.command', 'runtime/node'})

print('Release files built in', releases)
