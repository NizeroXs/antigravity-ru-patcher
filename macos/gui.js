#!/usr/bin/osascript -l JavaScript
'use strict';

ObjC.import('Cocoa');
ObjC.import('WebKit');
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
    const htmlPath = $(projectDir).stringByAppendingPathComponent('macos/ui.html').js;
    const modePath = $(projectDir).stringByAppendingPathComponent('macos/mode.txt').js;
    const mode = fm.fileExistsAtPath(modePath)
        ? $.NSString.stringWithContentsOfFileEncodingError(modePath, $.NSUTF8StringEncoding, null).js.trim()
        : 'region';

    const app = $.NSApplication.sharedApplication;
    app.setActivationPolicy($.NSApplicationActivationPolicyRegular);

    const rect = $.NSMakeRect(0, 0, 660, 476);
    const win = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(
        rect,
        $.NSWindowStyleMaskBorderless | $.NSWindowStyleMaskMiniaturizable,
        $.NSBackingStoreBuffered,
        false
    );
    win.setOpaque(false);
    win.setBackgroundColor($.NSColor.clearColor);
    win.setHasShadow(false);
    win.setMovableByWindowBackground(true);
    win.center;

    let activeTask = null;
    let activePipe = null;
    let activeErrPipe = null;
    let webView = null;
    let lastSeq = 0;
    let inTick = false;
    const smokeOut = ObjC.deepUnwrap($.NSProcessInfo.processInfo.environment).AGY_GUI_SMOKE_OUT || '';

    function evalJS(code) {
        webView.evaluateJavaScriptCompletionHandler(code, function () {});
    }

    function parseCoreResult(rawOut, rawErr) {
        const lines = (rawOut || '').trim().split(/\r?\n/).filter(Boolean);
        for (let i = lines.length - 1; i >= 0; i--) {
            try { return JSON.parse(lines[i]); } catch (_) {}
        }
        return { ok: false, text: (rawErr || rawOut || 'Неизвестная ошибка.').trim() };
    }

    function runCoreSync(action, appPath) {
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

    function startCoreAsync(action, appPath) {
        if (activeTask) return;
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
        activeTask = task;
        activePipe = outPipe;
        activeErrPipe = errPipe;
    }

    function handleMessage(msg) {
        if (msg.cmd === 'close') {
            app.terminate(win);
        } else if (msg.cmd === 'smokeReport') {
            if (smokeOut) {
                $(JSON.stringify(msg.payload, null, 2)).writeToFileAtomicallyEncodingError(smokeOut, true, $.NSUTF8StringEncoding, null);
            }
            app.terminate(win);
        } else if (msg.cmd === 'ready') {
            const st = runCoreSync('status', '');
            st.mode = mode;
            evalJS('window.setInstallerInit(' + JSON.stringify(st) + ');');
            if (smokeOut) {
                const probe = 'setTimeout(() => { try { const c = document.getElementById("glassCanvas"); window.__agyPost({ cmd: "smokeReport", payload: { ready: true, status: ' + JSON.stringify(st) + ', dom: { width: c.width, height: c.height, badge: document.getElementById("modeBadge").textContent, install: document.getElementById("installBtn").textContent, restore: document.getElementById("restoreBtn").textContent, browse: document.getElementById("browseBtn").textContent, statusText: document.getElementById("statusText").textContent } } }); } catch (e) { window.__agyPost({ cmd: "smokeReport", payload: { ready: false, err: String(e) } }); } }, 150);';
                evalJS(probe);
            }
        } else if (msg.cmd === 'browse') {
            const panel = $.NSOpenPanel.openPanel;
            panel.canChooseFiles = true;
            panel.canChooseDirectories = false;
            panel.allowsMultipleSelection = false;
            panel.treatsFilePackagesAsDirectories = false;
            panel.directoryURL = $.NSURL.fileURLWithPath('/Applications');
            panel.title = 'Выберите Antigravity.app';
            if (panel.runModal === $.NSModalResponseOK) {
                const url = panel.URLs.objectAtIndex(0);
                const chosen = url.path.js;
                const st = runCoreSync('status', chosen);
                evalJS('window.applyStatus(' + JSON.stringify(st) + ');');
            }
        } else if (msg.cmd === 'install' || msg.cmd === 'restore') {
            startCoreAsync(msg.cmd, msg.app || '');
        }
    }

    ObjC.registerSubclass({
        name: 'AgyTimerHandler',
        superclass: 'NSObject',
        methods: {
            'tick:': {
                types: ['void', ['id']],
                implementation: function () {
                    if (inTick) return;
                    inTick = true;
                    try {
                        const titleObj = webView ? webView.title : null;
                        const titleStr = (titleObj && !titleObj.isNil()) ? titleObj.js : '';
                        if (titleStr.startsWith('AGYMSG:')) {
                            const rest = titleStr.slice(7);
                            const colonIdx = rest.indexOf(':');
                            if (colonIdx > 0) {
                                const seq = Number(rest.slice(0, colonIdx));
                                if (seq > lastSeq) {
                                    lastSeq = seq;
                                    const msg = JSON.parse(rest.slice(colonIdx + 1));
                                    evalJS('window.__agyAck(' + seq + ');');
                                    handleMessage(msg);
                                }
                            }
                        }
                        if (!activeTask || activeTask.isRunning) return;
                        const outData = activePipe.fileHandleForReading.readDataToEndOfFile;
                        const errData = activeErrPipe.fileHandleForReading.readDataToEndOfFile;
                        const rawOut = $.NSString.alloc.initWithDataEncoding(outData, $.NSUTF8StringEncoding).js || '';
                        const rawErr = $.NSString.alloc.initWithDataEncoding(errData, $.NSUTF8StringEncoding).js || '';
                        activeTask = null;
                        activePipe = null;
                        activeErrPipe = null;
                        const parsed = parseCoreResult(rawOut, rawErr);
                        evalJS('window.setBusy(false); window.applyStatus(' + JSON.stringify(parsed) + ');');
                    } finally {
                        inTick = false;
                    }
                }
            }
        }
    });

    ObjC.registerSubclass({
        name: 'AgyAppDelegate',
        superclass: 'NSObject',
        methods: {
            'applicationShouldTerminateAfterLastWindowClosed:': {
                types: ['bool', ['id']],
                implementation: function () { return true; }
            }
        }
    });

    ObjC.registerSubclass({
        name: 'AgyDragHandleView',
        superclass: 'NSView',
        methods: {
            'mouseDown:': {
                types: ['void', ['id']],
                implementation: function (event) {
                    win.performWindowDragWithEvent(event);
                }
            }
        }
    });

    const config = $.WKWebViewConfiguration.alloc.init;
    webView = $.WKWebView.alloc.initWithFrameConfiguration(win.contentView.bounds, config);
    webView.setValueForKey($.NSNumber.numberWithBool(false), 'drawsBackground');
    webView.autoresizingMask = $.NSViewWidthSizable | $.NSViewHeightSizable;
    win.contentView.addSubview(webView);

    const dragHandle = $.AgyDragHandleView.alloc.initWithFrame($.NSMakeRect(0, 350, 565, 126));
    win.contentView.addSubview(dragHandle);

    const html = $.NSString.stringWithContentsOfFileEncodingError(htmlPath, $.NSUTF8StringEncoding, null);
    webView.loadHTMLStringBaseURL(html, $.NSURL.fileURLWithPath($(projectDir).stringByAppendingPathComponent('macos').js));

    const timerHandler = $.AgyTimerHandler.alloc.init;
    $.NSTimer.scheduledTimerWithTimeIntervalTargetSelectorUserInfoRepeats(0.05, timerHandler, 'tick:', $(), true);

    const delegate = $.AgyAppDelegate.alloc.init;
    app.setDelegate(delegate);
    win.makeKeyAndOrderFront(win);
    app.activateIgnoringOtherApps(true);
    app.run();
}
