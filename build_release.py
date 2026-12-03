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
    archive(dist / folder, releases / (folder + '.zip'))

for arch in ('x64', 'arm64'):
    for mode in ('region', 'full'):
        suffix = 'Patch-RU' if mode == 'full' else 'Patch'
        name = f'Antigravity-{suffix}-2.37.0-Linux-{arch}'
        stage = dist / name
        stage.mkdir(exist_ok=True)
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

print('Release files built in', releases)
