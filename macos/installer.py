#!/usr/bin/env python3
"""Experimental macOS installer; native testing has not been performed."""

import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

VERSION = "2.37.0"
ASAR_HASH = "7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f"
TRANSLATED_HASH = "6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3"
SERVERS = {
    "8246e1b23b51b650a208ceb6ae25a936f5c8208bfae20a755d3824220ca43c19":
        "171fdb05680b283fba9b5c5bf12924af0f8cd642f4fac9cce62a8a646e4882ef",
    "77058158e9bd820498b413b82ddd345bec344403427c7c865d1b21b9d282483c":
        "e2973a78d854f42453bdbb044e03be1d9164d5a21f1766fe8f88d6fe26db8b5b",
}
LIBRARY_EXCEPTION = "com.apple.security.cs.disable-library-validation"
PROJECT = Path(__file__).resolve().parent.parent
PACKAGE = Path(__file__).resolve().parent
BACKUP_ROOT = Path.home() / "Library/Application Support/Antigravity-Patcher/Backups"


def command(args, *, check=True):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if check and result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip() or "Системная команда завершилась ошибкой.")
    return result


def dialog(message, buttons, default=1):
    script = '''on run argv
      set dialogText to item 1 of argv
      set defaultButton to (item 2 of argv) as integer
      set choices to items 3 thru -1 of argv
      try
        return button returned of (display dialog dialogText buttons choices default button defaultButton with title "Antigravity — экспериментальный патч")
      on error number -128
        return "Отмена"
      end try
    end run'''
    return command(["/usr/bin/osascript", "-e", script, message, str(default), *buttons]).stdout.decode("utf-8").strip()


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_stopped():
    result = command(["/bin/ps", "-axo", "comm="], check=False)
    processes = result.stdout.decode("utf-8", "replace").splitlines()
    if any("/Antigravity.app/Contents/" in p and (p.rstrip().endswith("/Antigravity") or p.rstrip().endswith("/language_server")) for p in processes):
        raise RuntimeError("Закройте Antigravity через Cmd+Q и повторите попытку.")


def find_app():
    candidates = [Path.home() / "Applications/Antigravity.app", Path("/Applications/Antigravity.app")]
    found = [p for p in candidates if p.is_dir() and not p.is_symlink()]
    if len(found) != 1:
        raise RuntimeError("Найдите единственную Antigravity.app в /Applications или ~/Applications. Другие копии временно переместите.")
    app = found[0]
    if not os.access(app.parent, os.W_OK):
        raise RuntimeError("Нет прав на изменение папки программы. Закройте приложение, переместите Antigravity.app в ~/Applications через Finder и повторите попытку.")
    return app


def paths(app):
    resources = app / "Contents/Resources"
    return resources / "app.asar", resources / "bin/language_server"


def backup_path(app):
    key = hashlib.sha256(os.fsencode(str(app))).hexdigest()[:20]
    return BACKUP_ROOT / VERSION / key


def inspect_original(app):
    info_path = app / "Contents/Info.plist"
    with info_path.open("rb") as file:
        info = plistlib.load(file)
    if info.get("CFBundleIdentifier") != "com.google.antigravity" or info.get("CFBundleShortVersionString") != VERSION:
        raise RuntimeError("Поддерживается только оригинальная Antigravity App 2.37.0.")
    asar, server = paths(app)
    if any(not p.is_file() or p.is_symlink() for p in (info_path, asar, server)):
        raise RuntimeError("Файлы программы отсутствуют или являются ссылками.")
    original_asar, original_server = sha(asar), sha(server)
    if original_asar != ASAR_HASH or original_server not in SERVERS:
        raise RuntimeError("Файлы отличаются от проверенной версии. Установите оригинальную Antigravity 2.37.0 и повторите попытку.")
    command(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)])
    display = command(["/usr/bin/codesign", "-d", "--verbose=4", str(app)])
    signature = (display.stdout + display.stderr).decode("utf-8", "replace")
    if "TeamIdentifier=EQHXZ8M8AV" not in signature.splitlines() or "Authority=Developer ID Application: Google LLC (EQHXZ8M8AV)" not in signature.splitlines():
        raise RuntimeError("Подпись приложения не принадлежит проверенной сборке Google. Операция отменена.")
    return original_server


def ditto(source, target):
    command(["/usr/bin/ditto", "--rsrc", "--extattr", "--acl", str(source), str(target)])


def sign(path, *extra):
    command(["/usr/bin/codesign", "--force", "--sign", "-", *extra, str(path)])


def verify(path):
    command(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(path)])


def entitlements(path):
    raw = command(["/usr/bin/codesign", "-d", "--entitlements", "-", "--xml", str(path)]).stdout
    data = plistlib.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        raise RuntimeError("Не удалось прочитать права приложения.")
    return data


def bundle_fingerprint(app):
    asar, server = paths(app)
    files = [asar, server, app / "Contents/Info.plist", app / "Contents/_CodeSignature/CodeResources"]
    return {str(p.relative_to(app)): sha(p) for p in files}


def patch_server(server, original_hash):
    data = server.read_bytes()
    if hashlib.sha256(data).hexdigest() != original_hash or data.count(b"ineligible") != 23 or b"inexigible" in data:
        raise RuntimeError("Региональный компонент не совпал с проверенной сборкой.")
    patched = data.replace(b"ineligible", b"inexigible")
    if hashlib.sha256(patched).hexdigest() != SERVERS[original_hash]:
        raise RuntimeError("Патч не прошёл проверку.")
    temporary = server.with_name(server.name + ".patch-tmp")
    try:
        with temporary.open("xb") as file:
            file.write(patched)
            file.flush()
            os.fsync(file.fileno())
        shutil.copystat(server, temporary)
        os.replace(temporary, server)
    finally:
        temporary.unlink(missing_ok=True)


def build_russian(asar, work):
    source = PROJECT / "localization"
    node = PROJECT / "runtime/node"
    if not node.is_file():
        raise RuntimeError("В комплекте не найден Node.js для этой архитектуры.")
    localizer = work / "localization"
    shutil.copytree(source, localizer)
    fake_app = work / "app-for-build"
    (fake_app / "resources").mkdir(parents=True)
    shutil.copy2(asar, fake_app / "resources/app.asar")
    command([str(node), str(localizer / "localize.cjs"), "build", str(fake_app)])
    built = localizer / "backups" / VERSION / "app.asar.preview"
    if sha(built) != TRANSLATED_HASH:
        raise RuntimeError("Сборка перевода не прошла проверку.")
    shutil.copy2(built, asar)


def swap_bundle(app, candidate, transaction):
    require_stopped()
    old = transaction / "previous.app"
    os.replace(app, old)
    try:
        os.replace(candidate, app)
    except Exception:
        os.replace(old, app)
        raise
    try:
        verify(app)
    except Exception:
        os.replace(app, candidate)
        os.replace(old, app)
        raise


@contextmanager
def transaction_dir(app, prefix):
    transaction = Path(tempfile.mkdtemp(prefix=prefix, dir=str(app.parent)))
    try:
        yield transaction
    except Exception as error:
        if (transaction / "previous.app").exists():
            raise RuntimeError(f"Не удалось полностью отменить замену. Исходная копия сохранена в {transaction / 'previous.app'}. Не удаляйте её. Также сохранена резервная копия в {backup_path(app)}. Ошибка: {error}") from error
        shutil.rmtree(transaction, ignore_errors=True)
        raise
    else:
        shutil.rmtree(transaction, ignore_errors=True)


def install(app, translate):
    require_stopped()
    original_server = inspect_original(app)
    backup = backup_path(app)
    if dialog("Потребуется добавить исключение Library Validation к главному приложению. Это ослабляет проверку загружаемых библиотек. Подпись Google будет заменена локальной ad-hoc подписью. Проверки на Mac пока не было. Продолжить?", ["Отмена", "Продолжить"], 1) != "Продолжить":
        return "Установка отменена."

    backup.parent.mkdir(parents=True, exist_ok=True)
    try:
        original = backup / "Antigravity.app"
        if not backup.exists():
            backup.mkdir(mode=0o700)
            ditto(app, original)
        elif not original.is_dir():
            raise RuntimeError("Резервная копия неполная. Проверьте папку резервных копий перед повторной установкой.")
        inspect_original(original)
        if bundle_fingerprint(app) != bundle_fingerprint(original):
            raise RuntimeError("Сохранённая копия отличается от программы. Установка отменена.")
        with transaction_dir(app, ".antigravity-patch-") as transaction:
            stage = transaction / "staged.app"
            ditto(app, stage)
            inspect_original(stage)
            asar, server = paths(stage)
            patch_server(server, original_server)
            if translate:
                build_russian(asar, transaction)
            sign(server, "--preserve-metadata=identifier,entitlements,flags,runtime")
            command(["/usr/bin/codesign", "--verify", "--strict", str(server)])
            data = entitlements(stage)
            data[LIBRARY_EXCEPTION] = True
            plist = transaction / "entitlements.plist"
            with plist.open("wb") as file:
                plistlib.dump(data, file)
            sign(stage, "--preserve-metadata=identifier,flags,runtime", "--entitlements", str(plist))
            verify(stage)
            if entitlements(stage) != data:
                raise RuntimeError("Права приложения после подписи не совпали с ожидаемыми.")
            record = {"app": str(app), "version": VERSION, "original_server": original_server,
                      "original": bundle_fingerprint(original), "installed": bundle_fingerprint(stage)}
            record_file = backup / "record.json"
            record_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            if bundle_fingerprint(app) != record["original"]:
                raise RuntimeError("Приложение изменилось во время подготовки. Установка отменена.")
            swap_bundle(app, stage, transaction)
    except Exception:
        # Preserve the full backup, even if a signing or swap operation fails.
        raise
    return "Патч установлен. Запуск и вход на этой версии macOS ещё не проверены. Оригинальная программа сохранена для восстановления."


def restore(app):
    require_stopped()
    backup = backup_path(app)
    original = backup / "Antigravity.app"
    record_path = backup / "record.json"
    if not original.is_dir() or not record_path.is_file():
        raise RuntimeError("Резервная копия и сведения для восстановления не найдены.")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if record.get("app") != str(app) or record.get("version") != VERSION:
        raise RuntimeError("Резервная копия относится к другой установке.")
    inspect_original(original)
    if bundle_fingerprint(original) != record.get("original"):
        raise RuntimeError("Резервная копия изменилась. Восстановление отменено.")
    verify(app)
    if bundle_fingerprint(app) != record.get("installed"):
        raise RuntimeError("Приложение изменилось после установки. Восстановление отменено, чтобы не перезаписать обновление.")
    with transaction_dir(app, ".antigravity-restore-") as transaction:
        stage = transaction / "restored.app"
        ditto(original, stage)
        inspect_original(stage)
        if bundle_fingerprint(stage) != record["original"]:
            raise RuntimeError("Копия для восстановления не совпала с оригиналом.")
        swap_bundle(app, stage, transaction)
    return "Оригинал и его подпись восстановлены. Резервная копия сохранена."


def main():
    if sys.platform != "darwin":
        raise RuntimeError("Этот экспериментальный установщик предназначен только для macOS.")
    try:
        mode = (PACKAGE / "mode.txt").read_text(encoding="utf-8").strip()
    except OSError as error:
        raise RuntimeError("Не найден файл режима комплекта. Распакуйте весь архив заново.") from error
    if mode not in ("region", "full"):
        raise RuntimeError("Неизвестный режим комплекта. Скачайте архив заново.")
    title = "Патч и русский перевод" if mode == "full" else "Региональный патч"
    action = dialog(f"ЭКСПЕРИМЕНТАЛЬНЫЙ УСТАНОВЩИК ДЛЯ ANTIGRAVITY 2.37.0.\n\n{title}\n\nРабота на macOS ещё не проверена. Полная копия приложения будет сохранена для отката.\n\nВыберите действие:", ["Отмена", "Восстановить", "Установить"], 3)
    if action == "Отмена":
        return
    app = find_app()
    if action == "Восстановить":
        message = restore(app)
    else:
        message = install(app, mode == "full")
    dialog(message, ["Закрыть"])


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        dialog("Действие не завершено.\n\n" + str(error), ["Закрыть"])
        sys.exit(1)
