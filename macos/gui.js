#!/usr/bin/osascript -l JavaScript
'use strict';

ObjC.import('Cocoa');
ObjC.import('Foundation');

function run(argv) {
    const fm = $.NSFileManager.defaultManager;
    let projectDir = '';
    for (let i = 0; i < argv.length - 1; i++) {
        if (argv[i] === '--project') projectDir = argv[i + 1];
    }
    if (!projectDir) {
        projectDir = $(fm.currentDirectoryPath.js).stringByDeletingLastPathComponent.js;
    }

    const corePath = $(projectDir).stringByAppendingPathComponent('macos/core.js').js;
    const modePath = $(projectDir).stringByAppendingPathComponent('macos/mode.txt').js;
    const mode = fm.fileExistsAtPath(modePath)
        ? $.NSString.stringWithContentsOfFileEncodingError(modePath, $.NSUTF8StringEncoding, null).js.trim()
        : 'region';

    const app = $.NSApplication.sharedApplication;
    app.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
    app.activateIgnoringOtherApps(true);

    const smokeOut = ObjC.deepUnwrap($.NSProcessInfo.processInfo.environment).AGY_GUI_SMOKE_OUT || '';

    function parseCoreResult(rawOut, rawErr) {
        const lines = (rawOut || '').trim().split(/\r?\n/).filter(Boolean);
        for (let i = lines.length - 1; i >= 0; i--) {
            try { return JSON.parse(lines[i]); } catch (_) {}
        }
        return { ok: false, text: (rawErr || rawOut || 'Неизвестная ошибка.').trim() };
    }

    function runCore(action, appPath) {
        const task = $.NSTask.alloc.init;
        task.executableURL = $.NSURL.fileURLWithPath('/usr/bin/osascript');
        const args = ['-l', 'JavaScript', corePath, '--action', action, '--mode', mode, '--project', projectDir];
        if (appPath) { args.push('--app', appPath); }
        task.arguments = $(args);
        const outPipe = $.NSPipe.pipe;
        const errPipe = $.NSPipe.pipe;
        task.standardOutput = outPipe;
        task.standardError = errPipe;
        task.launchAndReturnError(null);
        const outData = outPipe.fileHandleForReading.readDataToEndOfFile;
        const errData = errPipe.fileHandleForReading.readDataToEndOfFile;
        task.waitUntilExit;
        const outTxt = $.NSString.alloc.initWithDataEncoding(outData, $.NSUTF8StringEncoding).js || '';
        const errTxt = $.NSString.alloc.initWithDataEncoding(errData, $.NSUTF8StringEncoding).js || '';
        return parseCoreResult(outTxt, errTxt);
    }

    function showMessage(title, text, isError) {
        const a = $.NSAlert.alloc.init;
        a.messageText = title;
        a.informativeText = text || '';
        a.alertStyle = isError ? $.NSAlertStyleCritical : $.NSAlertStyleInformational;
        a.addButtonWithTitle('ОК');
        app.activateIgnoringOtherApps(true);
        a.runModal;
    }

    function confirmSignatureChange() {
        const a = $.NSAlert.alloc.init;
        a.messageText = 'Изменение подписи и прав macOS';
        a.informativeText =
            'Для запуска модифицированной Antigravity.app установщик:\n\n' +
            '• Сохранит полную резервную копию оригинала для отката кнопкой «ВОССТАНОВИТЬ».\n' +
            '• Заменит подпись разработчика Google локальной ad-hoc подписью (-).\n' +
            '• Добавит исключение com.apple.security.cs.disable-library-validation главному приложению.\n\n' +
            'Существующие записи Keychain и вход в аккаунт могут потребовать повторного подтверждения. Продолжить установку?';
        a.alertStyle = $.NSAlertStyleWarning;
        a.addButtonWithTitle('Продолжить');
        a.addButtonWithTitle('Отмена');
        app.activateIgnoringOtherApps(true);
        return a.runModal === $.NSAlertFirstButtonReturn;
    }

    function buildMainAlert(currentApp, st) {
        const a = $.NSAlert.alloc.init;
        a.messageText = mode === 'full'
            ? 'Antigravity 2.37.0 — Патч + Русификатор (macOS)'
            : 'Antigravity 2.37.0 — Только патч региона (macOS)';
        const shownPath = currentApp || st.app || '/Applications/Antigravity.app';
        a.informativeText =
            'Приложение: ' + shownPath + '\n\n' +
            'Статус: ' + (st.text || 'Проверка…') + '\n\n' +
            'Перед изменением закройте Antigravity (Cmd+Q).\n' +
            'Полная резервная копия для отката создаётся автоматически.';
        a.alertStyle = $.NSAlertStyleInformational;
        a.addButtonWithTitle('УСТАНОВИТЬ');
        a.addButtonWithTitle('ВОССТАНОВИТЬ');
        a.addButtonWithTitle('Выбрать…');
        a.addButtonWithTitle('Закрыть');
        return a;
    }

    let currentApp = '';
    if (smokeOut) {
        const st = runCore('status', currentApp);
        const alert = buildMainAlert(currentApp, st);
        alert.layout;
        const buttons = [];
        const arr = alert.buttons;
        const n = arr.count;
        for (let i = 0; i < n; i++) {
            buttons.push(ObjC.unwrap(arr.objectAtIndex(i).title));
        }
        const payload = {
            ready: true,
            mode: mode,
            ui: 'native-nsalert',
            status: st,
            buttons: buttons,
            messageText: ObjC.unwrap(alert.messageText),
            informativeText: ObjC.unwrap(alert.informativeText)
        };
        $(JSON.stringify(payload, null, 2)).writeToFileAtomicallyEncodingError(smokeOut, true, $.NSUTF8StringEncoding, null);
        return;
    }

    while (true) {
        const st = runCore('status', currentApp);
        if (st.app) currentApp = st.app;
        const alert = buildMainAlert(currentApp, st);
        app.activateIgnoringOtherApps(true);
        const resp = alert.runModal;

        if (resp === $.NSAlertFirstButtonReturn) {
            if (!confirmSignatureChange()) continue;
            const res = runCore('install', currentApp);
            if (res.app) currentApp = res.app;
            showMessage(res.ok ? 'Готово' : 'Не удалось выполнить действие', res.text, !res.ok);
        } else if (resp === $.NSAlertFirstButtonReturn + 1) {
            const res = runCore('restore', currentApp);
            if (res.app) currentApp = res.app;
            showMessage(res.ok ? 'Готово' : 'Не удалось выполнить действие', res.text, !res.ok);
        } else if (resp === $.NSAlertFirstButtonReturn + 2) {
            const panel = $.NSOpenPanel.openPanel;
            panel.canChooseFiles = true;
            panel.canChooseDirectories = false;
            panel.allowsMultipleSelection = false;
            panel.treatsFilePackagesAsDirectories = false;
            panel.directoryURL = $.NSURL.fileURLWithPath('/Applications');
            panel.title = 'Выберите Antigravity.app';
            app.activateIgnoringOtherApps(true);
            if (panel.runModal === $.NSModalResponseOK) {
                currentApp = panel.URLs.objectAtIndex(0).path.js;
            }
        } else {
            break;
        }
    }
}
