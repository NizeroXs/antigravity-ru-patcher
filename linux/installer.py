#!/usr/bin/env python3
"""Antigravity 2.37.0 patch and optional Russian translation for Linux."""

import fcntl
import hashlib
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

VERSION = '2.37.0'
ASAR_ORIGINAL = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
ASAR_RUSSIAN = '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3'
BUILDS = {
    'x64': ('1c572c0fdcf24d5d85d9a9daf97f631ed7265b4b8af3d9702fdf62041cb2369b',
            '5cbd3b903f533644a8ca1eba7b54549cfc9f9294ade4ea3206f9cfeed0394ba1'),
    'arm64': ('fb69ae2716a7e7e125cb7565a85bcffb5d94354a710464fad115ecf4046089e9',
              '1b22dba33cf648d07717a114903b8c81fc5176d9f772821abae5292c893b6a7b'),
}
PACKAGE = Path(__file__).resolve().parent
BACKUPS = Path.home() / '.local/share/antigravity-ru-patcher/backups' / VERSION


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, data, mode):
    fd, filename = tempfile.mkstemp(prefix='.antigravity-patch-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(filename, stat.S_IMODE(mode))
        os.replace(filename, path)
    finally:
        if os.path.exists(filename):
            os.unlink(filename)


def asar_version(data):
    if len(data) < 16:
        raise ValueError('Не удалось прочитать версию Antigravity.')
    marker, header_size, pickle_size, json_size = struct.unpack_from('<IIII', data)
    start = header_size + 8
    if marker != 4 or pickle_size + 4 != header_size or 16 + json_size > start or start > len(data):
        raise ValueError('Файл приложения повреждён или имеет неизвестный формат.')
    header = json.loads(data[16:16 + json_size])
    item = header['files']['package.json']
    offset, size = int(item['offset']), int(item['size'])
    if offset < 0 or size < 0 or start + offset + size > len(data):
        raise ValueError('Некорректное содержимое файла приложения.')
    return json.loads(data[start + offset:start + offset + size])['version']


def reject_running_app(app):
    proc = Path('/proc')
    if not proc.is_dir():
        raise RuntimeError('Не удалось проверить запущенные процессы. Закройте Antigravity и используйте систему с /proc.')
    for pid in proc.iterdir():
        if not pid.name.isdigit() or int(pid.name) == os.getpid():
            continue
        try:
            exe = (pid / 'exe').resolve(strict=True)
            # Antigravity and its language server reside in the selected installation.
            if app in exe.parents and exe.name in ('antigravity', 'language_server'):
                raise RuntimeError('Закройте Antigravity и повторите установку.')
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue


def read_original(backup, current, expected_original, expected_patched, label):
    digest = sha256(current)
    if digest not in (expected_original, expected_patched):
        raise ValueError(f'{label} отличается от проверенной версии 2.37.0. Изменения отменены.')
    if backup.exists():
        data = backup.read_bytes()
        if sha256(data) != expected_original:
            raise ValueError(f'Резервная копия {label} повреждена: {backup}')
        return data
    if digest != expected_original:
        raise ValueError(f'{label} уже изменён, а его исходная резервная копия не найдена. Переустановите Antigravity 2.37.0.')
    return current


def prepare_translation(original):
    node = PACKAGE / 'runtime/node'
    source = PACKAGE / 'localization'
    if not node.is_file() or not (source / 'localize.cjs').is_file():
        raise FileNotFoundError('Не найдены файлы русификатора. Распакуйте весь архив заново.')
    with tempfile.TemporaryDirectory(prefix='antigravity-ru-build-') as name:
        work = Path(name)
        kit = work / 'localization'
        shutil.copytree(source, kit, ignore=shutil.ignore_patterns('backups', '__pycache__'))
        fake = work / 'app/resources'
        fake.mkdir(parents=True)
        (fake / 'app.asar').write_bytes(original)
        result = subprocess.run([str(node), str(kit / 'localize.cjs'), 'build', str(fake.parent)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180)
        if result.returncode:
            raise RuntimeError('Не удалось собрать перевод. ' + result.stderr[-500:])
        output = (kit / 'backups' / VERSION / 'app.asar.preview').read_bytes()
        if sha256(output) != ASAR_RUSSIAN:
            raise ValueError('Результат сборки перевода не прошёл проверку.')
        return output


def apply_or_restore(directory, mode, restore):
    app = Path(directory).expanduser().resolve(strict=True)
    server = app / 'resources/bin/language_server'
    archive = app / 'resources/app.asar'
    if not server.is_file() or not archive.is_file():
        raise ValueError('Выберите папку Antigravity, в которой находятся папка resources и файл antigravity.')
    if server.resolve().parent != server.parent.resolve() or archive.resolve().parent != archive.parent.resolve():
        raise ValueError('Файлы программы ссылаются за пределы папки установки. Изменения отменены.')
    reject_running_app(app)
    original_server_data = server.read_bytes()
    archive_data = archive.read_bytes()
    if asar_version(archive_data) != VERSION:
        raise ValueError(f'Этот комплект подготовлен для Antigravity {VERSION}.')
    server_hash = sha256(original_server_data)
    match = next(((arch, hashes) for arch, hashes in BUILDS.items() if server_hash in hashes), None)
    if match is None:
        raise ValueError('Версия файла language_server не распознана. Изменения отменены.')
    arch, (server_original_hash, server_patched_hash) = match
    backup_dir = BACKUPS / arch
    backup_dir.mkdir(parents=True, exist_ok=True)
    with (backup_dir / 'patch.lock').open('a+b') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Установщик уже запущен.')
        original_server = read_original(backup_dir / 'language_server.original', original_server_data,
                                        server_original_hash, server_patched_hash, 'language_server')
        patched_server = original_server.replace(b'ineligible', b'inexigible')
        if original_server.count(b'ineligible') != 23 or b'inexigible' in original_server or sha256(patched_server) != server_patched_hash:
            raise ValueError('Региональный патч не прошёл проверку.')
        originals = [(server, original_server, original_server_data)]
        changes = [(server, original_server if restore else patched_server, original_server_data)]
        if mode == 'full':
            original_asar = read_original(backup_dir / 'app.asar.original', archive_data,
                                          ASAR_ORIGINAL, ASAR_RUSSIAN, 'app.asar')
            originals.append((archive, original_asar, archive_data))
            translation = original_asar if restore else prepare_translation(original_asar)
            changes.append((archive, translation, archive_data))
        reject_running_app(app)
        for path, _, before in changes:
            if sha256(path.read_bytes()) != sha256(before):
                raise RuntimeError('Файлы программы изменились во время подготовки. Повторите попытку.')
            if not os.access(path.parent, os.W_OK):
                raise PermissionError(f'Нет права записи в {path.parent}.')
        for path, original, _ in originals:
            backup = backup_dir / ('language_server.original' if path == server else 'app.asar.original')
            if not backup.exists():
                atomic_write(backup, original, path.stat().st_mode)
        written = []
        try:
            for path, after, before in changes:
                if sha256(after) == sha256(before):
                    continue
                if sha256(path.read_bytes()) != sha256(before):
                    raise RuntimeError(f'Файл изменился во время установки: {path.name}.')
                file_mode = path.stat().st_mode
                atomic_write(path, after, file_mode)
                written.append((path, before, file_mode))
        except Exception as error:
            rollback_errors = []
            for path, previous, file_mode in reversed(written):
                try:
                    atomic_write(path, previous, file_mode)
                except Exception as rollback_error:
                    rollback_errors.append(f'{path}: {rollback_error}')
            if rollback_errors:
                raise RuntimeError(f'Не удалось выполнить автоматический откат. Резервные копии: {backup_dir}. Ошибки: {rollback_errors}') from error
            raise


def find_installation():
    candidates = [Path.home() / 'Applications/Antigravity-x64', Path.home() / 'Applications/Antigravity-arm64',
                  Path('/opt/antigravity/Antigravity-x64'), Path('/opt/antigravity/Antigravity-arm64'),
                  Path('/opt/antigravity'), Path.home() / '.local/share/antigravity']
    return next((str(p) for p in candidates if (p / 'resources/bin/language_server').is_file()), '')


def main():
    try:
        mode = (PACKAGE / 'mode.txt').read_text(encoding='utf-8').strip()
        if mode not in ('region', 'full'):
            raise ValueError('Неизвестный вариант установщика.')
    except Exception as error:
        messagebox.showerror('Ошибка установщика', str(error))
        return 1
    root = tk.Tk()
    root.title('Патч Antigravity 2.37.0')
    root.resizable(False, False)
    frame = tk.Frame(root, padx=20, pady=18)
    frame.pack(fill='both', expand=True)
    title = 'Патч и русский перевод' if mode == 'full' else 'Региональный патч'
    tk.Label(frame, text=f'{title} — Antigravity {VERSION}', font=('TkDefaultFont', 12, 'bold')).pack(anchor='w')
    tk.Label(frame, text='Закройте Antigravity. Укажите её папку и нажмите кнопку.', pady=8).pack(anchor='w')
    row = tk.Frame(frame)
    row.pack(fill='x')
    path = tk.StringVar(value=find_installation())
    tk.Entry(row, textvariable=path, width=58).pack(side='left', fill='x', expand=True)
    def choose():
        chosen = filedialog.askdirectory(title='Выберите папку Antigravity')
        if chosen:
            path.set(chosen)
    tk.Button(row, text='Выбрать папку', command=choose).pack(side='left', padx=(6, 0))
    buttons = tk.Frame(frame, pady=12)
    buttons.pack()
    def run(restore):
        if not path.get().strip():
            messagebox.showwarning('Выберите папку', 'Укажите папку Antigravity.')
            return
        install.config(state='disabled')
        undo.config(state='disabled')
        root.config(cursor='watch')
        root.update_idletasks()
        try:
            apply_or_restore(path.get().strip(), mode, restore)
            messagebox.showinfo('Готово', 'Исходные файлы восстановлены.' if restore else 'Установка завершена. Можно открыть Antigravity.')
        except Exception as error:
            messagebox.showerror('Не удалось выполнить действие', str(error))
        finally:
            root.config(cursor='')
            install.config(state='normal')
            undo.config(state='normal')
    install = tk.Button(buttons, text='УСТАНОВИТЬ', width=22, command=lambda: run(False))
    install.pack(side='left', padx=4)
    undo = tk.Button(buttons, text='ВОССТАНОВИТЬ ОРИГИНАЛ', width=26, command=lambda: run(True))
    undo.pack(side='left', padx=4)
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
