#!/usr/bin/env python3
"""Antigravity 2.37.0 patch and optional Russian translation for Linux."""

import errno
import hashlib
import json
import os
import platform
import queue
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

try:
    import fcntl
except ImportError:  # pragma: no cover - allows unit testing on non-POSIX hosts
    fcntl = None

try:
    import pwd
except ImportError:  # pragma: no cover - allows unit testing on non-POSIX hosts
    pwd = None

try:
    from . import glass
except ImportError:
    import glass

VERSION = '2.37.0'
ASAR_ORIGINAL = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
ASAR_RUSSIAN = '161d1b44d19ae38d701c332d39b72b4d543f230c77e4f09eda719428f5d04fff'
ASAR_PREVIOUS_RUSSIAN = '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3'
ASAR_PATCHED_HASHES = (ASAR_RUSSIAN, ASAR_PREVIOUS_RUSSIAN)
BUILDS = {
    'x64': ('1c572c0fdcf24d5d85d9a9daf97f631ed7265b4b8af3d9702fdf62041cb2369b',
            '5cbd3b903f533644a8ca1eba7b54549cfc9f9294ade4ea3206f9cfeed0394ba1'),
    'arm64': ('fb69ae2716a7e7e125cb7565a85bcffb5d94354a710464fad115ecf4046089e9',
              '1b22dba33cf648d07717a114903b8c81fc5176d9f772821abae5292c893b6a7b'),
}
PACKAGE = Path(__file__).resolve().parent


def invoking_user_home():
    """Return the invoking user's home directory, resolving SUDO_USER or PKEXEC_UID."""
    if pwd is not None:
        sudo_user = os.environ.get('SUDO_USER', '').strip()
        if sudo_user and sudo_user != 'root':
            try:
                return Path(pwd.getpwnam(sudo_user).pw_dir)
            except KeyError:
                pass
        pkexec_uid = os.environ.get('PKEXEC_UID', '').strip()
        if pkexec_uid.isdigit():
            try:
                return Path(pwd.getpwuid(int(pkexec_uid)).pw_dir)
            except KeyError:
                pass
    return Path.home()


def _invoking_user_ids():
    """Return (uid, gid) of the invoking non-root user when running elevated."""
    if pwd is None or not hasattr(os, 'geteuid') or os.geteuid() != 0:
        return None
    sudo_user = os.environ.get('SUDO_USER', '').strip()
    if sudo_user and sudo_user != 'root':
        try:
            entry = pwd.getpwnam(sudo_user)
            return entry.pw_uid, entry.pw_gid
        except KeyError:
            pass
    pkexec_uid = os.environ.get('PKEXEC_UID', '').strip()
    if pkexec_uid.isdigit() and int(pkexec_uid) != 0:
        try:
            entry = pwd.getpwuid(int(pkexec_uid))
            return entry.pw_uid, entry.pw_gid
        except KeyError:
            pass
    return None


def resolve_backups_dir():
    """Resolve backup storage under the invoking user's local share directory."""
    return invoking_user_home() / '.local/share/antigravity-ru-patcher/backups' / VERSION


def fallback_backups_dir():
    """Return Path.home() backup directory for recovering pre-fix sudo/pkexec backups."""
    return Path.home() / '.local/share/antigravity-ru-patcher/backups' / VERSION


BACKUPS = resolve_backups_dir()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _ensure_dir_owned(path, owner_ids=None):
    """Create directory tree, assigning invoking-user ownership to newly created dirs when elevated."""
    missing = []
    cur = path
    while not cur.exists():
        missing.append(cur)
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    path.mkdir(parents=True, exist_ok=True)
    if owner_ids is not None and hasattr(os, 'chown'):
        for d in reversed(missing):
            try:
                os.chown(d, owner_ids[0], owner_ids[1])
            except OSError:
                pass


def atomic_write(path, data, mode, owner_ids=None):
    fd, filename = tempfile.mkstemp(prefix='.antigravity-patch-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(filename, stat.S_IMODE(mode))
        if owner_ids is not None and hasattr(os, 'chown'):
            try:
                os.chown(filename, owner_ids[0], owner_ids[1])
            except OSError:
                pass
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


def _find_existing_backup(backup_dir, arch, filename):
    primary = backup_dir / filename
    if primary.exists():
        return primary
    # Fall back to Path.home() only when BACKUPS points to the automatic user backup root
    # (not an isolated test override) and an older sudo/pkexec backup exists under Path.home().
    if backup_dir == resolve_backups_dir() / arch:
        legacy = fallback_backups_dir() / arch / filename
        if legacy != primary and legacy.exists():
            return legacy
    return primary


def read_original(backup, current, expected_original, expected_patched, label):
    patched_set = (expected_patched,) if isinstance(expected_patched, str) else tuple(expected_patched)
    digest = sha256(current)
    if digest not in (expected_original, *patched_set):
        raise ValueError(f'{label} отличается от проверенной версии {VERSION}. Изменения отменены.')
    if backup.exists():
        data = backup.read_bytes()
        if sha256(data) != expected_original:
            raise ValueError(f'Резервная копия {label} повреждена: {backup}')
        return data
    if digest != expected_original:
        raise ValueError(f'{label} уже изменён, а его исходная резервная копия не найдена. Переустановите Antigravity {VERSION}.')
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
        try:
            result = subprocess.run([str(node), str(kit / 'localize.cjs'), 'build', str(fake.parent)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    text=True, encoding='utf-8', errors='replace', timeout=180)
        except OSError as error:
            machine = platform.machine() or 'неизвестная'
            if error.errno == errno.EACCES:
                raise RuntimeError(
                    f'Нет прав на запуск встроенного Node.js (архитектура системы: {machine}). '
                    'Разрешите выполнение runtime/node или скачайте архив для вашей архитектуры (x64 или arm64).'
                ) from error
            raise RuntimeError(
                f'Несовместимая архитектура платформы для встроенного Node.js ({machine}): {error}. '
                'Скачайте архив установщика, подходящий для вашей архитектуры (x64 или arm64).'
            ) from error
        if result.returncode:
            raise RuntimeError('Не удалось собрать перевод. ' + result.stderr[-500:])
        output = (kit / 'backups' / VERSION / 'app.asar.preview').read_bytes()
        if sha256(output) != ASAR_RUSSIAN:
            raise ValueError('Результат сборки перевода не прошёл проверку.')
        return output


def _acquire_lock(lock_file):
    if fcntl is None:
        return
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError('Установщик уже запущен.')


def apply_or_restore(directory, mode, restore, progress_callback=None):
    if mode not in ('region', 'full'):
        raise ValueError('Неизвестный вариант установщика.')
    app = Path(directory).expanduser().resolve(strict=True)
    server = app / 'resources/bin/language_server'
    archive = app / 'resources/app.asar'
    if not server.is_file() or not archive.is_file():
        raise ValueError('Выберите папку Antigravity, в которой находятся папка resources и файл antigravity.')
    if server.resolve().parent != server.parent.resolve() or archive.resolve().parent != archive.parent.resolve():
        raise ValueError('Файлы программы ссылаются за пределы папки установки. Изменения отменены.')
    reject_running_app(app)
    if progress_callback:
        progress_callback('Проверка файлов Antigravity…')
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
    user_ids = _invoking_user_ids() if backup_dir == resolve_backups_dir() / arch else None
    _ensure_dir_owned(backup_dir, owner_ids=user_ids)
    lock_path = backup_dir / 'patch.lock'
    with lock_path.open('a+b') as lock:
        if user_ids is not None and hasattr(os, 'chown'):
            try:
                os.chown(lock_path, user_ids[0], user_ids[1])
            except OSError:
                pass
        _acquire_lock(lock)

        server_backup = _find_existing_backup(backup_dir, arch, 'language_server.original')
        original_server = read_original(server_backup, original_server_data,
                                        server_original_hash, server_patched_hash, 'language_server')
        patched_server = original_server.replace(b'ineligible', b'inexigible')
        if original_server.count(b'ineligible') != 23 or b'inexigible' in original_server or sha256(patched_server) != server_patched_hash:
            raise ValueError('Региональный патч не прошёл проверку.')

        originals = [(server, original_server, original_server_data)]
        changes = [(server, original_server if restore else patched_server, original_server_data)]
        archive_hash = sha256(archive_data)

        if mode == 'full':
            if restore:
                if archive_hash != ASAR_ORIGINAL:
                    asar_backup = _find_existing_backup(backup_dir, arch, 'app.asar.original')
                    original_asar = read_original(asar_backup, archive_data,
                                                  ASAR_ORIGINAL, ASAR_PATCHED_HASHES, 'app.asar')
                    changes.append((archive, original_asar, archive_data))
                status_message = 'Исходные файлы восстановлены.'
            else:
                asar_backup = _find_existing_backup(backup_dir, arch, 'app.asar.original')
                original_asar = read_original(asar_backup, archive_data,
                                              ASAR_ORIGINAL, ASAR_PATCHED_HASHES, 'app.asar')
                originals.append((archive, original_asar, archive_data))
                if archive_hash == ASAR_RUSSIAN:
                    translation = archive_data
                else:
                    if progress_callback:
                        progress_callback('Сборка русского перевода (Node ASAR)…')
                    translation = prepare_translation(original_asar)
                changes.append((archive, translation, archive_data))
                status_message = 'Патч и русский перевод установлены. Можно открыть Antigravity.'
        else:
            if restore:
                if archive_hash in ASAR_PATCHED_HASHES:
                    asar_backup = _find_existing_backup(backup_dir, arch, 'app.asar.original')
                    if asar_backup.exists():
                        restored_asar = asar_backup.read_bytes()
                        if sha256(restored_asar) != ASAR_ORIGINAL:
                            raise ValueError(f'Резервная копия app.asar повреждена: {asar_backup}')
                        changes.append((archive, restored_asar, archive_data))
                        status_message = 'Исходные файлы (региональный патч и русский перевод) восстановлены.'
                    else:
                        status_message = 'Региональный патч снят; перевод app.asar оставлен (резервная копия не найдена).'
                else:
                    status_message = 'Исходные файлы восстановлены.'
            else:
                if archive_hash in ASAR_PATCHED_HASHES:
                    status_message = 'Региональный патч установлен; существующий русский перевод сохранён. Можно открыть Antigravity.'
                else:
                    status_message = 'Региональный патч установлен. Можно открыть Antigravity.'

        reject_running_app(app)
        if progress_callback:
            progress_callback('Запись изменений…')
        for path, _, before in changes:
            if sha256(path.read_bytes()) != sha256(before):
                raise RuntimeError('Файлы программы изменились во время подготовки. Повторите попытку.')
            if not os.access(path.parent, os.W_OK):
                raise PermissionError(f'Нет права записи в {path.parent}.')

        if not restore:
            for path, original, _ in originals:
                backup = backup_dir / ('language_server.original' if path == server else 'app.asar.original')
                if not backup.exists():
                    atomic_write(backup, original, path.stat().st_mode, owner_ids=user_ids)

        written = []
        try:
            for path, after, before in changes:
                if sha256(after) == sha256(before):
                    continue
                if sha256(path.read_bytes()) != sha256(before):
                    raise RuntimeError(f'Файл изменился во время установки: {path.name}.')
                file_stat = path.stat()
                file_mode = file_stat.st_mode
                target_owner = None
                if hasattr(os, 'geteuid') and os.geteuid() == 0:
                    target_owner = (file_stat.st_uid, file_stat.st_gid)
                atomic_write(path, after, file_mode, owner_ids=target_owner)
                written.append((path, before, file_mode, target_owner))
        except Exception as error:
            rollback_errors = []
            for path, previous, file_mode, target_owner in reversed(written):
                try:
                    atomic_write(path, previous, file_mode, owner_ids=target_owner)
                except Exception as rollback_error:
                    rollback_errors.append(f'{path}: {rollback_error}')
            if rollback_errors:
                raise RuntimeError(f'Не удалось выполнить автоматический откат. Резервные копии: {backup_dir}. Ошибки: {rollback_errors}') from error
            raise

    return status_message


def find_installation():
    home = invoking_user_home()
    candidates = [
        home / 'Applications/Antigravity-x64',
        home / 'Applications/Antigravity-arm64',
        home / 'Applications/Antigravity',
        Path('/opt/antigravity'),
        Path('/opt/antigravity/Antigravity-x64'),
        Path('/opt/antigravity/Antigravity-arm64'),
        Path('/usr/share/antigravity'),
        Path('/usr/lib/antigravity'),
        home / '.local/share/antigravity',
    ]
    which_bin = shutil.which('antigravity')
    if which_bin:
        try:
            resolved = Path(which_bin).resolve()
            candidates.append(resolved.parent)
            candidates.append(resolved.parent.parent)
        except OSError:
            candidates.append(Path(which_bin).parent)
    return next((str(p) for p in candidates if (p / 'resources/bin/language_server').is_file()), '')


def read_mode():
    mode = (PACKAGE / 'mode.txt').read_text(encoding='utf-8').strip()
    if mode not in ('region', 'full'):
        raise ValueError('Неизвестный вариант установщика.')
    return mode


class GlassPillButton:
    """Interactive Canvas Liquid Glass pill button with hover/pressed/disabled states."""

    def __init__(self, canvas, assets, prefix, x, y, w, h, label, command, font, text_color='#F4F8FF', disabled_color='#7C8DA8'):
        self.canvas = canvas
        self.assets = assets
        self.prefix = prefix
        self.s = assets.s
        self.x = self.s(x)
        self.y = self.s(y)
        self.w = self.s(w)
        self.h = self.s(h)
        self.cx = self.s(x + w * 0.5)
        self.cy = self.s(y + h * 0.5)
        self.command = command
        self.text_color = text_color
        self.disabled_color = disabled_color
        self.enabled = True
        self.hovered = False
        self.pressed = False
        self.tag = f'glass_btn_{prefix}'

        self.img_id = canvas.create_image(
            self.cx, self.cy, image=assets.get(f'{prefix}_normal'), tags=(self.tag,)
        )
        self.txt_id = canvas.create_text(
            self.cx, self.cy, text=label, font=font, fill=text_color, tags=(self.tag,)
        )

    def contains(self, px, py):
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h

    def _refresh(self):
        if not self.enabled:
            state = 'disabled'
            fill = self.disabled_color
            dy = 0
        elif self.pressed:
            state = 'pressed'
            fill = self.text_color
            dy = self.s(1)
        elif self.hovered:
            state = 'hover'
            fill = '#FFFFFF'
            dy = 0
        else:
            state = 'normal'
            fill = self.text_color
            dy = 0
        self.canvas.itemconfigure(self.img_id, image=self.assets.get(f'{self.prefix}_{state}'))
        self.canvas.itemconfigure(self.txt_id, fill=fill)
        self.canvas.coords(self.txt_id, self.cx, self.cy + dy)

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not self.enabled:
            self.hovered = False
            self.pressed = False
        self._refresh()

    def set_hovered(self, hovered):
        if not self.enabled:
            hovered = False
        if self.hovered != hovered:
            self.hovered = hovered
            self._refresh()

    def set_pressed(self, pressed):
        if not self.enabled:
            pressed = False
        if self.pressed != pressed:
            self.pressed = pressed
            self._refresh()

    def reset_interaction(self):
        if self.hovered or self.pressed:
            self.hovered = False
            self.pressed = False
            self._refresh()


class InstallerUI:
    """iOS 27 Liquid Glass Tkinter UI with non-blocking threaded operations."""

    def __init__(self, root, mode, show_dialogs=True):
        self.root = root
        self.mode = mode
        self.show_dialogs = show_dialogs
        self.busy = False
        self.anim_step = 0
        self.anim_job = None
        self.poll_job = None

        self.assets = glass.load_glass_assets(root)
        s = self.assets.s
        self.s = s
        self.font_family = glass.pick_linux_sans_font(root)

        win_w = s(glass.WINDOW_W)
        win_h = s(glass.WINDOW_H)
        root.title(f'Патч Antigravity {VERSION}')
        root.configure(bg=glass.BG_HEX)
        root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=win_w, height=win_h, bg=glass.BG_HEX, bd=0, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)

        # Backdrop + R=32px refracting Liquid Glass card
        self.canvas.create_image(0, 0, anchor='nw', image=self.assets.get('backdrop'))
        self.canvas.create_image(
            s(glass.CARD_X - glass.CARD_PAD),
            s(glass.CARD_Y - glass.CARD_PAD),
            anchor='nw',
            image=self.assets.get('card'),
        )

        # Header eyebrow pill + full-width title + subtitle (prevents any font-width collision)
        title_text = 'Патч и русский перевод' if mode == 'full' else 'Региональный патч'
        badge_text = f'ANTIGRAVITY {VERSION}  •  ПАТЧ + RU' if mode == 'full' else f'ANTIGRAVITY {VERSION}  •  ТОЛЬКО ПАТЧ'
        badge_w = s(190) if mode == 'full' else s(208)
        badge_fill = '#182442' if mode == 'full' else '#13273D'
        badge_outline = '#BF5AF2' if mode == 'full' else '#00D4FF'
        badge_text_color = '#E6CCFF' if mode == 'full' else '#8CEBFF'

        self._draw_badge(s(70), s(62), badge_w, s(24), s(12), badge_text, badge_fill, badge_outline, badge_text_color)

        self.canvas.create_text(
            s(70), s(96), anchor='nw',
            text=f'{title_text} — Antigravity {VERSION}',
            font=(self.font_family, -s(18), 'bold'), fill='#F5F8FF',
        )

        self.canvas.create_text(
            s(70), s(126), anchor='nw',
            text='Закройте Antigravity. Укажите её папку и выберите действие.',
            font=(self.font_family, -s(12)), fill='#B6C6E2',
        )

        # Path bar label + recessed path bar + 'Выбрать…' glass pill
        self.canvas.create_text(
            s(70), s(162), anchor='nw',
            text='ПАПКА УСТАНОВКИ ANTIGRAVITY',
            font=(self.font_family, -s(10), 'bold'), fill='#88A2CB',
        )

        pb_cx = s(glass.PATHBAR_X + glass.PATHBAR_W * 0.5)
        pb_cy = s(glass.PATHBAR_Y + glass.PATHBAR_H * 0.5)
        self.pathbar_img_id = self.canvas.create_image(pb_cx, pb_cy, image=self.assets.get('pathbar_normal'))

        detected = find_installation()
        self.path_var = tk.StringVar(value=detected)
        self.path_entry = tk.Entry(
            self.canvas,
            textvariable=self.path_var,
            font=(self.font_family, -s(12)),
            bg=glass.ENTRY_BG_HEX,
            fg='#EFF5FF',
            insertbackground='#00D4FF',
            selectbackground='#007AFF',
            selectforeground='#FFFFFF',
            disabledbackground=glass.ENTRY_BG_HEX,
            disabledforeground='#6D7F9E',
            bd=0,
            highlightthickness=0,
            relief='flat',
        )
        self.canvas.create_window(
            pb_cx, pb_cy,
            width=s(glass.PATHBAR_W - 26),
            height=s(glass.PATHBAR_H - 16),
            window=self.path_entry,
        )
        self.path_entry.bind('<FocusIn>', lambda _e: self.canvas.itemconfigure(self.pathbar_img_id, image=self.assets.get('pathbar_focus')))
        self.path_entry.bind('<FocusOut>', lambda _e: self.canvas.itemconfigure(self.pathbar_img_id, image=self.assets.get('pathbar_normal')))

        self.browse_btn = GlassPillButton(
            self.canvas, self.assets, 'btn_browse',
            glass.BROWSE_X, glass.BROWSE_Y, glass.BROWSE_W, glass.BROWSE_H,
            'Выбрать…', self.choose_folder,
            font=(self.font_family, -s(12), 'bold'), text_color='#E9F3FF',
        )

        # Inline Liquid Glass status panel + progress shimmer track
        st_cx = s(glass.STATUS_X + glass.STATUS_W * 0.5)
        st_cy = s(glass.STATUS_Y + glass.STATUS_H * 0.5)
        self.canvas.create_image(st_cx, st_cy, image=self.assets.get('status_panel'))
        self.status_dot_id = self.canvas.create_oval(
            s(88), s(266), s(98), s(276), fill='#00D4FF', outline='',
        )
        self.status_text_id = self.canvas.create_text(
            s(110), s(262), anchor='nw', width=s(500),
            text='', font=(self.font_family, -s(12)), fill='#DCE7FA',
        )
        # Progress bar track (hidden until busy)
        self.progress_bg_id = self.canvas.create_rectangle(
            s(88), s(310), s(612), s(314), fill='#15213B', outline='', state='hidden',
        )
        self.progress_fg_id = self.canvas.create_rectangle(
            s(88), s(310), s(200), s(314), fill='#00D4FF', outline='', state='hidden',
        )

        if detected:
            self.set_status('Папка Antigravity найдена автоматически. Всё готово к установке.', 'ready')
        else:
            self.set_status('Папка не найдена автоматически — нажмите «Выбрать…» и укажите её вручную.', 'warn')

        # Liquid Glass pill action buttons
        self.install_btn = GlassPillButton(
            self.canvas, self.assets, 'btn_install',
            glass.INSTALL_X, glass.INSTALL_Y, glass.INSTALL_W, glass.INSTALL_H,
            'УСТАНОВИТЬ', lambda: self.start_action(False),
            font=(self.font_family, -s(13), 'bold'), text_color='#FFFFFF',
        )
        self.restore_btn = GlassPillButton(
            self.canvas, self.assets, 'btn_restore',
            glass.RESTORE_X, glass.RESTORE_Y, glass.RESTORE_W, glass.RESTORE_H,
            'ВОССТАНОВИТЬ', lambda: self.start_action(True),
            font=(self.font_family, -s(13), 'bold'), text_color='#E8EEFF',
        )
        self.buttons = (self.browse_btn, self.install_btn, self.restore_btn)
        self._pressed_btn = None

        self.canvas.bind('<Motion>', self._on_canvas_motion)
        self.canvas.bind('<Leave>', self._on_canvas_leave)
        self.canvas.bind('<ButtonPress-1>', self._on_canvas_press)
        self.canvas.bind('<B1-Motion>', self._on_canvas_motion)
        self.canvas.bind('<ButtonRelease-1>', self._on_canvas_release)
        self.path_entry.bind('<Return>', lambda _e: self.start_action(False))

        self.canvas.create_text(
            s(glass.WINDOW_W * 0.5), s(442), anchor='n',
            text='Резервные копии сохраняются в ~/.local/share/antigravity-ru-patcher для безопасного отката.',
            font=(self.font_family, -s(10)), fill='#7A91B6',
        )

        # Center on screen cleanly
        root.update_idletasks()
        sw = max(root.winfo_screenwidth(), win_w)
        sh = max(root.winfo_screenheight(), win_h)
        pos_x = max(0, (sw - win_w) // 2)
        pos_y = max(0, (sh - win_h) // 2)
        root.geometry(f'{win_w}x{win_h}+{pos_x}+{pos_y}')

        root.protocol('WM_DELETE_WINDOW', self._on_close)
        root.after(15, self.assets.preload_interactive)

    def _button_at(self, x, y):
        for btn in self.buttons:
            if btn.enabled and btn.contains(x, y):
                return btn
        return None

    def _on_canvas_motion(self, event):
        if self.busy:
            return
        hit = self._button_at(event.x, event.y)
        for btn in self.buttons:
            btn.set_hovered(btn is hit)
            if self._pressed_btn is btn:
                btn.set_pressed(btn is hit)
        self.canvas.configure(cursor='hand2' if hit is not None else '')

    def _on_canvas_leave(self, _event=None):
        if self.busy:
            return
        for btn in self.buttons:
            btn.reset_interaction()
        self.canvas.configure(cursor='')

    def _on_canvas_press(self, event):
        if self.busy:
            return
        hit = self._button_at(event.x, event.y)
        self._pressed_btn = hit
        for btn in self.buttons:
            btn.set_pressed(btn is hit)

    def _on_canvas_release(self, event):
        pressed = self._pressed_btn
        self._pressed_btn = None
        if self.busy:
            return
        hit = self._button_at(event.x, event.y)
        for btn in self.buttons:
            btn.set_pressed(False)
            btn.set_hovered(btn is hit)
        self.canvas.configure(cursor='hand2' if hit is not None else '')
        if pressed is not None and pressed is hit and pressed.command:
            pressed.command()

    def _draw_badge(self, x, y, w, h, r, text, fill, outline, text_color):
        d = min(h, 2 * r)
        lw = max(1, self.s(1))
        self.canvas.create_oval(x, y, x + d, y + d, fill=fill, outline='')
        self.canvas.create_oval(x + w - d, y, x + w, y + d, fill=fill, outline='')
        self.canvas.create_rectangle(x + d * 0.5, y, x + w - d * 0.5, y + h, fill=fill, outline='')
        self.canvas.create_arc(x, y, x + d, y + d, start=90, extent=180, style='arc', outline=outline, width=lw)
        self.canvas.create_arc(x + w - d, y, x + w, y + d, start=270, extent=180, style='arc', outline=outline, width=lw)
        self.canvas.create_line(x + d * 0.5, y, x + w - d * 0.5, y, fill=outline, width=lw)
        self.canvas.create_line(x + d * 0.5, y + h, x + w - d * 0.5, y + h, fill=outline, width=lw)
        self.canvas.create_text(
            x + w * 0.5, y + h * 0.5, text=text,
            font=(self.font_family, -self.s(9), 'bold'), fill=text_color,
        )

    def set_status(self, text, kind='ready'):
        colors = {
            'ready': ('#00D4FF', '#DCE7FA'),
            'busy': ('#00D4FF', '#EFF6FF'),
            'success': ('#30D158', '#E2FBE9'),
            'warn': ('#FF9F0A', '#FFF0D6'),
            'error': ('#FF6B8B', '#FFE2E9'),
        }
        dot_col, txt_col = colors.get(kind, colors['ready'])
        display_text = text if len(text) <= 132 else text[:129].rstrip() + '…'
        self.canvas.itemconfigure(self.status_dot_id, fill=dot_col)
        self.canvas.itemconfigure(self.status_text_id, text=display_text, fill=txt_col)

    def choose_folder(self):
        if self.busy:
            return
        for btn in self.buttons:
            btn.reset_interaction()
        self.canvas.configure(cursor='')
        candidate = self.path_var.get().strip()
        initial = candidate if candidate and os.path.isdir(candidate) else str(invoking_user_home())
        chosen = filedialog.askdirectory(title='Выберите папку Antigravity', initialdir=initial, parent=self.root)
        if chosen:
            self.path_var.set(chosen)
            self.set_status('Папка выбрана. Нажмите «УСТАНОВИТЬ» или «ВОССТАНОВИТЬ».', 'ready')

    def _set_busy(self, busy):
        self.busy = busy
        self._pressed_btn = None
        self.install_btn.set_enabled(not busy)
        self.restore_btn.set_enabled(not busy)
        self.browse_btn.set_enabled(not busy)
        self.path_entry.configure(state='disabled' if busy else 'normal')
        cursor = 'watch' if busy else ''
        self.root.configure(cursor=cursor)
        self.canvas.configure(cursor=cursor)
        if busy:
            self.canvas.itemconfigure(self.progress_bg_id, state='normal')
            self.canvas.itemconfigure(self.progress_fg_id, state='normal')
            self._tick_animation()
        else:
            if self.anim_job is not None:
                self.root.after_cancel(self.anim_job)
                self.anim_job = None
            self.canvas.itemconfigure(self.progress_bg_id, state='hidden')
            self.canvas.itemconfigure(self.progress_fg_id, state='hidden')

    def _tick_animation(self):
        if not self.busy:
            return
        s = self.s
        x_min = s(88)
        x_max = s(612)
        bar_w = s(128)
        span = (x_max - x_min) + bar_w
        pos = x_min - bar_w + (self.anim_step * s(12)) % span
        self.canvas.coords(self.progress_fg_id, max(x_min, pos), s(310), min(x_max, pos + bar_w), s(314))
        self.anim_step += 1
        self.anim_job = self.root.after(30, self._tick_animation)

    def start_action(self, restore, worker_fn=None):
        if self.busy:
            return
        target = self.path_var.get().strip()
        if not target:
            self.set_status('Укажите папку Antigravity с подпапкой resources.', 'warn')
            if self.show_dialogs:
                messagebox.showwarning('Выберите папку', 'Укажите папку Antigravity.', parent=self.root)
            return

        self._set_busy(True)
        self.set_status('Выполняется восстановление…' if restore else 'Выполняется установка…', 'busy')
        work_queue = queue.Queue()
        fn = worker_fn or apply_or_restore

        def worker():
            try:
                message = fn(
                    target,
                    self.mode,
                    restore,
                    progress_callback=lambda msg: work_queue.put(('status', msg)),
                )
                work_queue.put(('done', message or ('Исходные файлы восстановлены.' if restore else 'Установка завершена. Можно открыть Antigravity.')))
            except Exception as error:
                work_queue.put(('error', str(error) or error.__class__.__name__))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        self.poll_job = self.root.after(40, self._poll_worker, work_queue)
        return thread

    def _poll_worker(self, work_queue):
        self.poll_job = None
        finished = None
        while True:
            try:
                kind, payload = work_queue.get_nowait()
            except queue.Empty:
                break
            if kind == 'status':
                self.set_status(payload, 'busy')
            else:
                finished = (kind, payload)

        if finished is None:
            self.poll_job = self.root.after(40, self._poll_worker, work_queue)
            return

        kind, payload = finished
        self._set_busy(False)
        if kind == 'done':
            self.set_status(payload, 'success')
            if self.show_dialogs:
                messagebox.showinfo('Готово', payload, parent=self.root)
        else:
            self.set_status(payload, 'error')
            if self.show_dialogs:
                messagebox.showerror('Не удалось выполнить действие', payload, parent=self.root)

    def _on_close(self):
        if self.busy:
            self.set_status('Дождитесь завершения текущей операции…', 'warn')
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    root.withdraw()
    try:
        mode = read_mode()
    except Exception as error:
        messagebox.showerror('Ошибка установщика', str(error), parent=root)
        root.destroy()
        return 1
    InstallerUI(root, mode)
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
