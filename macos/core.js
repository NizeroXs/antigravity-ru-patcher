#!/usr/bin/osascript -l JavaScript
'use strict';

ObjC.import('Foundation');
ObjC.import('stdlib');

const VERSION = '2.37.0';
const ASAR_ORIGINAL = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f';
const ASAR_RUSSIAN = '161d1b44d19ae38d701c332d39b72b4d543f230c77e4f09eda719428f5d04fff';
const ASAR_PREV_RUSSIAN = '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3';
const SERVERS = {
    '8246e1b23b51b650a208ceb6ae25a936f5c8208bfae20a755d3824220ca43c19':
        '171fdb05680b283fba9b5c5bf12924af0f8cd642f4fac9cce62a8a646e4882ef',
    '77058158e9bd820498b413b82ddd345bec344403427c7c865d1b21b9d282483c':
        'e2973a78d854f42453bdbb044e03be1d9164d5a21f1766fe8f88d6fe26db8b5b',
};
const LIBRARY_EXCEPTION = 'com.apple.security.cs.disable-library-validation';

const fm = $.NSFileManager.defaultManager;

function str(ns) { return ObjC.unwrap(ns); }

function pathJoin() {
    let p = String(arguments[0]);
    for (let i = 1; i < arguments.length; i++) {
        p = $(p).stringByAppendingPathComponent(String(arguments[i])).js;
    }
    return p;
}

function pathParent(p) {
    return $(p).stringByDeletingLastPathComponent.js;
}

function fileExists(p) {
    return fm.fileExistsAtPath(p);
}

function isDir(p) {
    const isD = Ref();
    const ok = fm.fileExistsAtPathIsDirectory(p, isD);
    return ok && Boolean(isD[0]);
}

function isSymlink(p) {
    const err = Ref();
    const attrs = fm.attributesOfItemAtPathError(p, err);
    if (!attrs || attrs.isNil()) return false;
    return ObjC.unwrap(attrs.fileType) === ObjC.unwrap($.NSFileTypeSymbolicLink);
}

function isFile(p) {
    return fileExists(p) && !isDir(p) && !isSymlink(p);
}

function isWritable(p) {
    return fm.isWritableFileAtPath(p);
}

function mkdirp(p, mode) {
    const err = Ref();
    const attrs = mode ? $({ NSFilePosixPermissions: mode }) : null;
    if (!fm.createDirectoryAtPathWithIntermediateDirectoriesAttributesError(p, true, attrs, err)) {
        throw new Error('Не удалось создать папку: ' + p);
    }
}

function rmrf(p) {
    if (!fileExists(p)) return;
    fm.removeItemAtPathError(p, null);
}

function readText(p) {
    const err = Ref();
    const s = $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, err);
    if (!s || s.isNil()) {
        throw new Error('Не удалось прочитать файл: ' + p);
    }
    return s.js;
}

function writeText(p, text) {
    const err = Ref();
    if (!$(text).writeToFileAtomicallyEncodingError(p, true, $.NSUTF8StringEncoding, err)) {
        throw new Error('Не удалось записать файл: ' + p);
    }
}

function runCmd(bin, args, check = true) {
    const task = $.NSTask.alloc.init;
    task.executableURL = $.NSURL.fileURLWithPath(bin);
    task.arguments = $(args);
    const outPipe = $.NSPipe.pipe;
    const errPipe = $.NSPipe.pipe;
    task.standardOutput = outPipe;
    task.standardError = errPipe;
    const err = Ref();
    if (!task.launchAndReturnError(err)) {
        const msg = err[0] && !err[0].isNil() ? err[0].localizedDescription.js : 'Не удалось запустить ' + bin;
        if (check) throw new Error(msg);
        return { code: 127, stdout: '', stderr: msg };
    }
    const outData = outPipe.fileHandleForReading.readDataToEndOfFile;
    const errData = errPipe.fileHandleForReading.readDataToEndOfFile;
    task.waitUntilExit;
    const stdout = $.NSString.alloc.initWithDataEncoding(outData, $.NSUTF8StringEncoding).js || '';
    const stderr = $.NSString.alloc.initWithDataEncoding(errData, $.NSUTF8StringEncoding).js || '';
    const code = Number(task.terminationStatus);
    if (check && code !== 0) {
        throw new Error((stderr || stdout || ('Команда завершилась с кодом ' + code)).trim());
    }
    return { code, stdout, stderr };
}

function sha256File(p) {
    const res = runCmd('/usr/bin/shasum', ['-a', '256', p]);
    return res.stdout.trim().split(/\s+/)[0].toLowerCase();
}

function sha256String(s) {
    const tmp = makeTempFile('agy-hash-');
    try {
        writeText(tmp, s);
        return sha256File(tmp);
    } finally {
        rmrf(tmp);
    }
}

function makeTempDir(parent, prefix) {
    const base = parent || $.NSTemporaryDirectory().js;
    const name = prefix + $.NSUUID.UUID.UUIDString.js.slice(0, 8).toLowerCase();
    const full = pathJoin(base, name);
    mkdirp(full, 0o700);
    return full;
}

function makeTempFile(prefix) {
    return pathJoin($.NSTemporaryDirectory().js, prefix + $.NSUUID.UUID.UUIDString.js.slice(0, 8).toLowerCase());
}

function getEnv(name, defVal) {
    const env = ObjC.deepUnwrap($.NSProcessInfo.processInfo.environment);
    return Object.prototype.hasOwnProperty.call(env, name) ? String(env[name]) : defVal;
}

function backupRoot() {
    const override = getEnv('AGY_MAC_BACKUP_ROOT', '');
    if (override) return override;
    return pathJoin($.NSHomeDirectory().js, 'Library/Application Support/Antigravity-Patcher/Backups');
}

function backupPathForApp(app) {
    const key = sha256String(app).slice(0, 20);
    return pathJoin(backupRoot(), VERSION, key);
}

function appPaths(app) {
    const res = pathJoin(app, 'Contents/Resources');
    return {
        info: pathJoin(app, 'Contents/Info.plist'),
        asar: pathJoin(res, 'app.asar'),
        server: pathJoin(res, 'bin/language_server'),
        codeRes: pathJoin(app, 'Contents/_CodeSignature/CodeResources'),
    };
}

function readPlist(p) {
    const data = $.NSData.dataWithContentsOfFile(p);
    if (!data || data.isNil()) throw new Error('Не удалось прочитать plist: ' + p);
    const err = Ref();
    const obj = $.NSPropertyListSerialization.propertyListWithDataOptionsFormatError(
        data, $.NSPropertyListMutableContainersAndLeaves, null, err
    );
    if (!obj || obj.isNil()) throw new Error('Некорректный формат plist: ' + p);
    return ObjC.deepUnwrap(obj);
}

function writePlist(p, obj) {
    const err = Ref();
    const data = $.NSPropertyListSerialization.dataWithPropertyListFormatOptionsError(
        $(obj), $.NSPropertyListXMLFormat_v1_0, 0, err
    );
    if (!data || data.isNil()) throw new Error('Не удалось сериализовать entitlements.plist');
    if (!data.writeToFileAtomically(p, true)) {
        throw new Error('Не удалось сохранить entitlements.plist');
    }
}

function requireStopped(app) {
    if (getEnv('AGY_SKIP_RUNNING_CHECK', '') === '1') return;
    const res = runCmd('/bin/ps', ['-axo', 'comm='], false);
    const lines = res.stdout.split(/\r?\n/);
    for (const raw of lines) {
        const line = raw.trim();
        if (!line) continue;
        if (line.startsWith(app + '/Contents/') ||
            (line.includes('/Antigravity.app/Contents/') &&
             (line.endsWith('/Antigravity') || line.endsWith('/language_server')))) {
            throw new Error('Закройте Antigravity через Cmd+Q и повторите попытку.');
        }
    }
}

function discoverCandidates() {
    const home = $.NSHomeDirectory().js;
    const all = [
        pathJoin(home, 'Applications/Antigravity.app'),
        '/Applications/Antigravity.app',
    ];
    return all.filter(p => isDir(p) && !isSymlink(p));
}

function resolveApp(explicitApp) {
    if (explicitApp) {
        const clean = $(explicitApp).stringByStandardizingPath.js.replace(/\/+$/, '');
        if (!clean || !isDir(clean) || isSymlink(clean)) {
            throw new Error('Выбранная папка Antigravity.app не найдена.');
        }
        return clean;
    }
    const found = discoverCandidates();
    if (found.length === 0) {
        throw new Error('Не найдена Antigravity.app в /Applications или ~/Applications. Укажите приложение кнопкой «Выбрать…».');
    }
    if (found.length > 1) {
        throw new Error('Найдено несколько копий Antigravity.app (' + found.join(' и ') + '). Выберите нужную кнопкой «Выбрать…» или оставьте одну копию.');
    }
    return found[0];
}

function ensureWritableApp(app) {
    const parent = pathParent(app);
    if (!isWritable(parent) || !isWritable(app)) {
        throw new Error('Нет прав на изменение «' + app + '». Закройте приложение, переместите Antigravity.app в ~/Applications через Finder и повторите попытку.');
    }
}

function inspectBundleHeader(app) {
    const p = appPaths(app);
    if (!isFile(p.info) || !isFile(p.asar) || !isFile(p.server)) {
        throw new Error('В выбранном бандле отсутствуют файлы Antigravity (Info.plist, app.asar или language_server).');
    }
    const info = readPlist(p.info);
    if (info.CFBundleIdentifier !== 'com.google.antigravity' || info.CFBundleShortVersionString !== VERSION) {
        throw new Error('Поддерживается только Antigravity App ' + VERSION + '. Найдено: ' + (info.CFBundleShortVersionString || 'неизвестно') + '.');
    }
    return p;
}

function hasGoogleSignature(app) {
    const v = runCmd('/usr/bin/codesign', ['--verify', '--deep', '--strict', app], false);
    if (v.code !== 0) return false;
    const d = runCmd('/usr/bin/codesign', ['-d', '--verbose=4', app], false);
    const lines = (d.stdout + '\n' + d.stderr).split(/\r?\n/);
    return lines.includes('TeamIdentifier=EQHXZ8M8AV') &&
           lines.includes('Authority=Developer ID Application: Google LLC (EQHXZ8M8AV)');
}

function inspectOriginal(app) {
    const p = inspectBundleHeader(app);
    const origAsar = sha256File(p.asar);
    const origServer = sha256File(p.server);
    if (origAsar !== ASAR_ORIGINAL || !Object.prototype.hasOwnProperty.call(SERVERS, origServer)) {
        throw new Error('Файлы приложения отличаются от оригинальной Antigravity ' + VERSION + '.');
    }
    if (!hasGoogleSignature(app)) {
        throw new Error('Подпись приложения не принадлежит оригинальной сборке Google LLC.');
    }
    return origServer;
}

function ditto(src, dst) {
    runCmd('/usr/bin/ditto', ['--rsrc', '--extattr', '--acl', src, dst]);
}

function codesignAdhoc(target, extraArgs) {
    const args = ['--force', '--sign', '-', ...extraArgs, target];
    runCmd('/usr/bin/codesign', args);
}

function verifyDeep(target) {
    runCmd('/usr/bin/codesign', ['--verify', '--deep', '--strict', target]);
}

function readEntitlements(target) {
    const res = runCmd('/usr/bin/codesign', ['-d', '--entitlements', '-', '--xml', target]);
    if (!res.stdout.trim()) return {};
    const data = $(res.stdout).dataUsingEncoding($.NSUTF8StringEncoding);
    const err = Ref();
    const obj = $.NSPropertyListSerialization.propertyListWithDataOptionsFormatError(
        data, $.NSPropertyListMutableContainersAndLeaves, null, err
    );
    if (!obj || obj.isNil()) throw new Error('Не удалось прочитать entitlements приложения.');
    return ObjC.deepUnwrap(obj);
}

function bundleFingerprint(app) {
    const p = appPaths(app);
    const res = {};
    for (const [k, full] of [
        ['Contents/Resources/app.asar', p.asar],
        ['Contents/Resources/bin/language_server', p.server],
        ['Contents/Info.plist', p.info],
        ['Contents/_CodeSignature/CodeResources', p.codeRes],
    ]) {
        if (!isFile(full)) throw new Error('Отсутствует файл для контрольной проверки: ' + k);
        res[k] = sha256File(full);
    }
    return res;
}

function equalFingerprints(a, b) {
    if (!a || !b) return false;
    const ka = Object.keys(a).sort();
    const kb = Object.keys(b).sort();
    if (ka.length !== kb.length) return false;
    return ka.every((k, i) => k === kb[i] && a[k] === b[k]);
}

function patchLanguageServer(serverPath, expectedOriginalHash) {
    const actualHash = sha256File(serverPath);
    if (actualHash !== expectedOriginalHash) {
        throw new Error('Несовпадение контрольной суммы исходного language_server.');
    }
    const rawData = $.NSData.dataWithContentsOfFile(serverPath);
    if (!rawData || rawData.isNil()) throw new Error('Не удалось прочитать language_server.');
    const mutable = $.NSMutableData.dataWithData(rawData);
    const needle = $('ineligible').dataUsingEncoding($.NSASCIIStringEncoding);
    const repl = $('inexigible').dataUsingEncoding($.NSASCIIStringEncoding);
    const total = Number(mutable.length);
    let pos = 0;
    let count = 0;
    while (pos <= total - 10) {
        const range = mutable.rangeOfDataOptionsRange(needle, 0, $.NSMakeRange(pos, total - pos));
        const loc = Number(range.location);
        if (loc >= total || Number(range.length) === 0) break;
        mutable.replaceBytesInRangeWithBytes(range, repl.bytes);
        count++;
        pos = loc + 10;
    }
    const checkPrev = mutable.rangeOfDataOptionsRange($('inexigible').dataUsingEncoding($.NSASCIIStringEncoding), 0, $.NSMakeRange(0, total));
    if (count !== 23 || Number(checkPrev.length) === 0) {
        throw new Error('Региональный патч не прошёл проверку (замен: ' + count + ').');
    }
    const tmp = serverPath + '.patch-tmp';
    try {
        if (!mutable.writeToFileAtomically(tmp, true)) {
            throw new Error('Не удалось записать временный language_server.');
        }
        runCmd('/bin/chmod', ['755', tmp]);
        const err = Ref();
        fm.removeItemAtPathError(serverPath, null);
        if (!fm.moveItemAtPathToPathError(tmp, serverPath, err)) {
            throw new Error('Не удалось заменить language_server.');
        }
    } finally {
        rmrf(tmp);
    }
    if (sha256File(serverPath) !== SERVERS[expectedOriginalHash]) {
        throw new Error('Хеш language_server после патча не совпал.');
    }
}

function buildRussianAsar(projectDir, asarPath, workDir) {
    const nodeBin = pathJoin(projectDir, 'runtime/node');
    const locSrc = pathJoin(projectDir, 'localization');
    if (!isFile(nodeBin) || !isFile(pathJoin(locSrc, 'localize.cjs'))) {
        throw new Error('В комплекте не найдены runtime/node или localization/. Распакуйте весь архив заново.');
    }
    // Clear Gatekeeper quarantine from bundled Node runtime inside extracted kit folder if present
    runCmd('/usr/bin/xattr', ['-d', 'com.apple.quarantine', nodeBin], false);
    runCmd('/bin/chmod', ['755', nodeBin], false);

    const localizer = pathJoin(workDir, 'localization');
    ditto(locSrc, localizer);
    const fakeApp = pathJoin(workDir, 'app-for-build');
    mkdirp(pathJoin(fakeApp, 'resources'));
    ditto(asarPath, pathJoin(fakeApp, 'resources/app.asar'));

    const res = runCmd(nodeBin, [pathJoin(localizer, 'localize.cjs'), 'build', fakeApp], false);
    if (res.code !== 0) {
        const msg = (res.stderr || res.stdout || '').trim();
        if (/bad cpu type|cannot execute binary|exec format/i.test(msg)) {
            throw new Error('Архитектура комплекта не совпадает с вашим Mac (проверьте Intel x64 или Apple Silicon arm64).');
        }
        throw new Error('Не удалось собрать русский перевод: ' + msg.slice(-400));
    }
    const built = pathJoin(localizer, 'backups', VERSION, 'app.asar.preview');
    if (!isFile(built) || sha256File(built) !== ASAR_RUSSIAN) {
        throw new Error('Сборка перевода не прошла проверку SHA-256.');
    }
    rmrf(asarPath);
    ditto(built, asarPath);
}

function swapBundle(app, candidate, transaction) {
    requireStopped(app);
    const prev = pathJoin(transaction, 'previous.app');
    const err = Ref();
    if (!fm.moveItemAtPathToPathError(app, prev, err)) {
        throw new Error('Не удалось переместить текущее приложение перед заменой.');
    }
    if (!fm.moveItemAtPathToPathError(candidate, app, err)) {
        fm.moveItemAtPathToPathError(prev, app, null);
        throw new Error('Не удалось установить подготовленное приложение.');
    }
    try {
        verifyDeep(app);
    } catch (e) {
        fm.moveItemAtPathToPathError(app, candidate, null);
        fm.moveItemAtPathToPathError(prev, app, null);
        throw e;
    }
}

function ensureBackup(app) {
    const backup = backupPathForApp(app);
    const original = pathJoin(backup, 'Antigravity.app');
    const recordPath = pathJoin(backup, 'record.json');

    if (fileExists(backup) && isDir(original)) {
        const origServer = inspectOriginal(original);
        let record = null;
        if (isFile(recordPath)) {
            record = JSON.parse(readText(recordPath));
        }
        return { backup, original, recordPath, record, origServer };
    }

    // Create atomic backup from verified untouched Google-signed app
    const origServer = inspectOriginal(app);
    mkdirp(pathParent(backup), 0o700);
    rmrf(backup);
    const tmpBackup = makeTempDir(pathParent(backup), '.agy-backup-tmp-');
    try {
        const tmpOrig = pathJoin(tmpBackup, 'Antigravity.app');
        ditto(app, tmpOrig);
        inspectOriginal(tmpOrig);
        const err = Ref();
        if (!fm.moveItemAtPathToPathError(tmpBackup, backup, err)) {
            throw new Error('Не удалось сохранить резервную копию.');
        }
    } finally {
        rmrf(tmpBackup);
    }
    return { backup, original, recordPath, record: null, origServer };
}

function assertSafeTargetState(app, original, record) {
    const curPaths = inspectBundleHeader(app);
    const curAsar = sha256File(curPaths.asar);
    const origFp = bundleFingerprint(original);

    if (hasGoogleSignature(app)) {
        const curFp = bundleFingerprint(app);
        if (!equalFingerprints(curFp, origFp)) {
            throw new Error('Текущее приложение отличается от сохранённой резервной копии.');
        }
        return 'original';
    }
    // Check if already patched by this tool (including repeat install or upgrade from previous v2.37.0-1)
    verifyDeep(app);
    if (![ASAR_ORIGINAL, ASAR_RUSSIAN, ASAR_PREV_RUSSIAN].includes(curAsar)) {
        throw new Error('Файл интерфейса (app.asar) изменён сторонней модификацией или обновлением. Сначала восстановите оригинал.');
    }
    if (record && record.installed) {
        const curFp = bundleFingerprint(app);
        if (equalFingerprints(curFp, record.installed)) {
            return 'installed-current';
        }
    }
    return 'installed-other';
}

function doStatus(explicitApp) {
    try {
        const app = resolveApp(explicitApp);
        const p = inspectBundleHeader(app);
        const asarH = sha256File(p.asar);
        const google = hasGoogleSignature(app);
        const writable = isWritable(pathParent(app)) && isWritable(app);
        const ui = asarH === ASAR_RUSSIAN ? 'русский (актуальный)'
            : asarH === ASAR_PREV_RUSSIAN ? 'русский (прежняя сборка)'
            : asarH === ASAR_ORIGINAL ? 'оригинал' : 'изменён';
        const sig = google ? 'оригинал Google' : 'локальная ad-hoc подпись';
        const backup = backupPathForApp(app);
        const hasBackup = isDir(pathJoin(backup, 'Antigravity.app'));
        return {
            ok: true,
            app,
            writable,
            google,
            hasBackup,
            text: 'Найдено: ' + app + ' (' + sig + ', интерфейс: ' + ui + ')' + (writable ? '' : ' — нет прав записи (переместите в ~/Applications)'),
        };
    } catch (e) {
        return { ok: false, app: explicitApp || '', writable: false, text: e.message || String(e) };
    }
}

function doInstall(explicitApp, mode, projectDir) {
    const translate = (mode === 'full');
    const app = resolveApp(explicitApp);
    requireStopped(app);
    ensureWritableApp(app);

    const { backup, original, recordPath, record, origServer } = ensureBackup(app);
    assertSafeTargetState(app, original, record);

    const parent = pathParent(app);
    const transaction = makeTempDir(parent, '.antigravity-patch-');
    let previousMoved = false;
    try {
        const stage = pathJoin(transaction, 'staged.app');
        ditto(original, stage);
        inspectOriginal(stage);
        const sp = appPaths(stage);
        patchLanguageServer(sp.server, origServer);
        if (translate) {
            buildRussianAsar(projectDir, sp.asar, transaction);
        }
        codesignAdhoc(sp.server, ['--preserve-metadata=identifier,entitlements,flags,runtime']);
        runCmd('/usr/bin/codesign', ['--verify', '--strict', sp.server]);

        const ent = readEntitlements(stage);
        ent[LIBRARY_EXCEPTION] = true;
        const plist = pathJoin(transaction, 'entitlements.plist');
        writePlist(plist, ent);
        codesignAdhoc(stage, ['--preserve-metadata=identifier,flags,runtime', '--entitlements', plist]);
        verifyDeep(stage);

        const newEnt = readEntitlements(stage);
        if (newEnt[LIBRARY_EXCEPTION] !== true) {
            throw new Error('Права приложения после подписи не совпали с ожидаемыми.');
        }

        const nextRecord = {
            app,
            version: VERSION,
            mode,
            original_server: origServer,
            original: bundleFingerprint(original),
            installed: bundleFingerprint(stage),
        };
        writeText(recordPath, JSON.stringify(nextRecord, null, 2) + '\n');

        previousMoved = true;
        swapBundle(app, stage, transaction);
        previousMoved = false;
        rmrf(transaction);
    } catch (e) {
        if (!previousMoved || !fileExists(pathJoin(transaction, 'previous.app'))) {
            rmrf(transaction);
            throw e;
        }
        throw new Error('Не удалось завершить замену. Предыдущая копия сохранена в ' + pathJoin(transaction, 'previous.app') + '. Ошибка: ' + (e.message || e));
    }

    return translate
        ? 'Патч региона и русский перевод установлены (ad-hoc подпись). Оригинальная программа сохранена для отката.'
        : 'Региональный патч установлен (ad-hoc подпись). Оригинальная программа сохранена для отката.';
}

function doRestore(explicitApp) {
    const app = resolveApp(explicitApp);
    requireStopped(app);
    ensureWritableApp(app);

    const backup = backupPathForApp(app);
    const original = pathJoin(backup, 'Antigravity.app');
    const recordPath = pathJoin(backup, 'record.json');
    if (!isDir(original) || !isFile(recordPath)) {
        throw new Error('Резервная копия и сведения для восстановления не найдены.');
    }
    const record = JSON.parse(readText(recordPath));
    if (record.app !== app || record.version !== VERSION) {
        throw new Error('Резервная копия относится к другой установке Antigravity.');
    }
    inspectOriginal(original);
    if (!equalFingerprints(bundleFingerprint(original), record.original)) {
        throw new Error('Резервная копия изменилась. Восстановление отменено.');
    }
    if (hasGoogleSignature(app) && equalFingerprints(bundleFingerprint(app), record.original)) {
        return 'Оригинальная Antigravity и её подпись Google уже восстановлены.';
    }
    verifyDeep(app);
    const curAsar = sha256File(appPaths(app).asar);
    if (!equalFingerprints(bundleFingerprint(app), record.installed) &&
        ![ASAR_ORIGINAL, ASAR_RUSSIAN, ASAR_PREV_RUSSIAN].includes(curAsar)) {
        throw new Error('Приложение изменилось извне после установки. Восстановление отменено.');
    }

    const parent = pathParent(app);
    const transaction = makeTempDir(parent, '.antigravity-restore-');
    let previousMoved = false;
    try {
        const stage = pathJoin(transaction, 'restored.app');
        ditto(original, stage);
        inspectOriginal(stage);
        if (!equalFingerprints(bundleFingerprint(stage), record.original)) {
            throw new Error('Копия для восстановления не совпала с оригиналом.');
        }
        previousMoved = true;
        swapBundle(app, stage, transaction);
        previousMoved = false;
        rmrf(transaction);
    } catch (e) {
        if (!previousMoved || !fileExists(pathJoin(transaction, 'previous.app'))) {
            rmrf(transaction);
            throw e;
        }
        throw new Error('Не удалось завершить восстановление. Копия сохранена в ' + pathJoin(transaction, 'previous.app') + '. Ошибка: ' + (e.message || e));
    }

    return 'Оригинал Antigravity 2.37.0 и исходная подпись Google восстановлены.';
}

function run(argv) {
    let action = 'status';
    let app = '';
    let mode = '';
    let projectDir = '';
    for (let i = 0; i < argv.length; i++) {
        if (argv[i] === '--action' && i + 1 < argv.length) action = argv[++i];
        else if (argv[i] === '--app' && i + 1 < argv.length) app = argv[++i];
        else if (argv[i] === '--mode' && i + 1 < argv.length) mode = argv[++i];
        else if (argv[i] === '--project' && i + 1 < argv.length) projectDir = argv[++i];
    }

    const scriptPath = $.NSBundle.mainBundle.executablePath.js; // fallback unused; require --project or resolve via cwd
    if (!projectDir) {
        projectDir = pathParent(fm.currentDirectoryPath.js);
    }
    if (!mode) {
        const modeFile = pathJoin(projectDir, 'macos/mode.txt');
        mode = fileExists(modeFile) ? readText(modeFile).trim() : 'region';
    }
    if (mode !== 'region' && mode !== 'full') {
        throw new Error('Неизвестный режим комплекта: ' + mode);
    }

    try {
        if (action === 'status') {
            return JSON.stringify(doStatus(app));
        }
        if (action === 'install') {
            return JSON.stringify({ ok: true, text: doInstall(app, mode, projectDir) });
        }
        if (action === 'restore') {
            return JSON.stringify({ ok: true, text: doRestore(app) });
        }
        throw new Error('Неизвестное действие: ' + action);
    } catch (e) {
        return JSON.stringify({ ok: false, text: e.message || String(e) });
    }
}
