param(
    [switch]$ReadOnly,
    [switch]$AutoSelect,
    [string]$AppPath
)
# Optional legacy Antigravity mod / DNS-patch detector. Changes nothing without explicit user confirmation.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

function Get-FileSha256([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try {
        ([BitConverter]::ToString($sha.ComputeHash($stream)) -replace '-', '').ToLowerInvariant()
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}

function Normalize-FullPath([string]$RawPath) {
    if ([string]::IsNullOrWhiteSpace($RawPath)) { return '' }
    $clean = $RawPath.Trim()
    if ($clean.StartsWith('"')) {
        $q = $clean.IndexOf('"', 1)
        if ($q -gt 1) { $clean = $clean.Substring(1, $q - 1) }
    } elseif ($clean -match '^([^,]+\.exe)(?:\s|,|$)') {
        $clean = $Matches[1]
    }
    $clean = $clean.Trim('"', ' ')
    try { return ([IO.Path]::GetFullPath($clean).TrimEnd('\')) } catch { return '' }
}

function Test-IsReparsePoint([string]$Path) {
    try {
        $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
        return (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)
    } catch {
        return $true
    }
}

function Get-Win32Processes([string]$Filter) {
    if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        return @(Get-CimInstance Win32_Process -Filter $Filter -ErrorAction Stop)
    }
    return @(Get-WmiObject Win32_Process -Filter $Filter -ErrorAction Stop)
}

function Get-DirSnapshot([string]$DirPath) {
    $files = @(Get-ChildItem -LiteralPath $DirPath -Recurse -File -Force -ErrorAction SilentlyContinue)
    $names = @($files | Sort-Object FullName | ForEach-Object { $_.Name + ':' + $_.Length })
    return ("$($files.Count)|" + ($names -join ';'))
}

$oldTasks = @('AG Unlocker DNS', 'AG Unlocker Watchdog')

$progDataAGUnlocker = [IO.Path]::GetFullPath((Join-Path $env:ProgramData 'AGUnlocker')).TrimEnd('\')
$progDataBypassRu   = [IO.Path]::GetFullPath((Join-Path $env:ProgramData 'AntigravityBypassRussia')).TrimEnd('\')
$localAGUnlocker    = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'AGUnlocker')).TrimEnd('\')
$localBypass        = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'AntigravityBypass')).TrimEnd('\')
$localAgyUnlock     = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'agy-unlock')).TrimEnd('\')

$helper = [IO.Path]::GetFullPath((Join-Path $progDataAGUnlocker 'ag_dns.exe'))
$knownHelpers = @(
    $helper,
    [IO.Path]::GetFullPath((Join-Path $progDataBypassRu 'ag_dns.exe')),
    [IO.Path]::GetFullPath((Join-Path $localAGUnlocker 'ag_dns.exe'))
)

$knownModDirs = @(
    @{ Path = $progDataBypassRu;  Tag = 'AntigravityBypassRussia';            NeedsAdmin = $true },
    @{ Path = $progDataAGUnlocker; Tag = 'AG Unlocker (ProgramData)';         NeedsAdmin = $true },
    @{ Path = $localAGUnlocker;    Tag = 'AG Unlocker (LocalAppData)';        NeedsAdmin = $false },
    @{ Path = $localBypass;        Tag = 'AntigravityBypass (LocalAppData)';  NeedsAdmin = $false },
    @{ Path = $localAgyUnlock;     Tag = 'agy-unlock (LocalAppData)';         NeedsAdmin = $false }
)

function Test-KnownHelperPath([string]$CandidatePath) {
    $norm = Normalize-FullPath $CandidatePath
    if ([string]::IsNullOrWhiteSpace($norm)) { return $false }
    foreach ($kh in $knownHelpers) {
        if ($norm.Equals($kh, [StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}

$oldDomains = @(
    'aicode.googleapis.com', 'daily-cloudcode-pa.googleapis.com', 'cloudcode-pa.googleapis.com',
    'generativelanguage.googleapis.com', '.generativelanguage.googleapis.com',
    '.gemini.google.com', 'gemini.google.com', '.gemini.google', 'gemini.google',
    '.gemini.gstatic.com', '.bard.google.com', '.generativeai.google', '.aistudio.google.com',
    'aistudio.google.com', '.ai.studio', 'ai.studio', '.ai.google.dev', 'ai.google.dev',
    '.makersuite.google.com', 'makersuite.google.com', '.alkalicore-pa.clients6.google.com',
    '.alkalimakersuite-pa.clients6.google.com', '.webchannel-alkalimakersuite-pa.clients6.google.com',
    '.alkalimakersuite-pa.googleapis.com', '.alkalimakersuiteapplets.pa.googleapis.com',
    '.notebooklm-pa.googleapis.com', '.notebooklm.googleapis.com', '.notebooklm.google',
    '.notebooklm.google.com', '.jules.google', '.jules.google.com', '.aisandbox-pa.googleapis.com',
    '.deepmind.com', '.deepmind.google', 'deepmind.google', '.aiplatform.googleapis.com',
    '.s-aiplatform.googleapis.com'
)
$comments = @('AG_UNLOCKER_NRPT_V2', 'ANTIGRAVITY-BYPASS-RUSSIA')
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$hosts = Join-Path $env:SystemRoot 'System32\drivers\etc\hosts'
$blockPattern = '(?ms)^# BEGIN ANTIGRAVITY-BYPASS-RUSSIA\r?\n.*?^# END ANTIGRAVITY-BYPASS-RUSSIA(?:\r?\n|$)'
$items = New-Object System.Collections.ArrayList
$warnings = New-Object System.Collections.ArrayList

function Add-Candidate([string]$Kind, [string]$Id, [string]$Label, [string]$Snapshot, [bool]$NeedsAdmin) {
    [void]$items.Add([pscustomobject]@{ Kind = $Kind; Id = $Id; Label = $Label; Snapshot = $Snapshot; NeedsAdmin = $NeedsAdmin })
}

function Task-Matches($Task, [string]$Name) {
    if (!$Task -or @($Task.Actions).Count -ne 1) { return $false }
    $execPath = Normalize-FullPath ([string]$Task.Actions[0].Execute)
    if (-not (Test-KnownHelperPath $execPath)) { return $false }
    if ($Name -eq 'AG Unlocker DNS') { return ([string]$Task.Actions[0].Arguments -ceq '--dns-forwarder') }
    if ($Name -eq 'AG Unlocker Watchdog') { return ([string]$Task.Actions[0].Arguments -ceq '--watchdog') }
    return $true
}

function Rule-Snapshot($Rule) {
    return (@{
        Name = [string]$Rule.Name
        Comment = [string]$Rule.Comment
        Namespace = @($Rule.Namespace | ForEach-Object { [string]$_ })
        NameServers = @($Rule.NameServers | ForEach-Object { [string]$_ })
    } | ConvertTo-Json -Compress -Depth 5)
}

# 1. Detect active ag_dns.exe processes first so user sees running task-manager binaries immediately
try {
    $procs = Get-Win32Processes "Name = 'ag_dns.exe'"
    foreach ($process in @($procs)) {
        if (!$process) { continue }
        $procId = [string]$process.ProcessId
        if ($process.ExecutablePath) {
            $exeFull = Normalize-FullPath ([string]$process.ExecutablePath)
            if (Test-KnownHelperPath $exeFull) {
                Add-Candidate 'process' $procId "Запущенный процесс ag_dns.exe (PID $procId): $exeFull" $exeFull $true
                [void]$warnings.Add("Процесс ag_dns.exe запущен (PID $procId). Отметьте его для остановки перед удалением файлов.")
            }
        } else {
            [void]$warnings.Add("Найден процесс ag_dns.exe (PID $procId), но путь недоступен.")
            if (-not $isAdmin) {
                Add-Candidate 'process-unverified' $procId "Процесс ag_dns.exe (PID $procId) — проверка и остановка" 'unverified-nonadmin' $true
            }
        }
    }
} catch { [void]$warnings.Add('Не удалось проверить запущенный процесс ag_dns.exe.') }

# 2. Scheduled tasks (known AG Unlocker tasks + any task executing a known ag_dns.exe helper)
if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) {
    $seenTasks = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($name in $oldTasks) {
        try {
            $task = Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
            if (Task-Matches $task $name) {
                $xml = Export-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction Stop
                $taskKey = "\|$name"
                if ($seenTasks.Add($taskKey)) {
                    Add-Candidate 'task' $taskKey "Задание планировщика: $name" $xml $true
                }
            }
        } catch { [void]$warnings.Add("Не удалось проверить задание $name.") }
    }

    try {
        $allTasks = @(Get-ScheduledTask -ErrorAction SilentlyContinue)
        foreach ($t in $allTasks) {
            if (!$t -or !$t.TaskName) { continue }
            $tPath = if ($t.TaskPath) { [string]$t.TaskPath } else { '\' }
            $taskKey = "$tPath|$($t.TaskName)"
            if ($seenTasks.Contains($taskKey)) { continue }
            $execMatches = $false
            foreach ($act in @($t.Actions)) {
                if ($act -and $act.Execute -and (Test-KnownHelperPath ([string]$act.Execute))) {
                    $execMatches = $true
                    break
                }
            }
            if ($execMatches) {
                try {
                    $xml = Export-ScheduledTask -TaskName $t.TaskName -TaskPath $tPath -ErrorAction Stop
                    if ($seenTasks.Add($taskKey)) {
                        Add-Candidate 'task' $taskKey "Задание планировщика: $tPath$($t.TaskName)" $xml $true
                    }
                } catch {}
            }
        }
    } catch {}
} else { [void]$warnings.Add('Проверка заданий планировщика недоступна.') }

# 3. Windows Services pointing strictly to known ag_dns.exe paths
try {
    $svcs = if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        Get-CimInstance Win32_Service -ErrorAction SilentlyContinue
    } else {
        Get-WmiObject Win32_Service -ErrorAction SilentlyContinue
    }
    foreach ($svc in @($svcs)) {
        if (!$svc -or -not ($svc.PSObject.Properties['PathName']) -or [string]::IsNullOrWhiteSpace($svc.PathName)) { continue }
        $svcPath = Normalize-FullPath ([string]$svc.PathName)
        if (Test-KnownHelperPath $svcPath) {
            $svcSnap = (@{ Name = [string]$svc.Name; DisplayName = [string]$svc.DisplayName; PathName = [string]$svc.PathName; StartMode = [string]$svc.StartMode } | ConvertTo-Json -Compress)
            Add-Candidate 'service' ([string]$svc.Name) "Служба Windows: $($svc.Name) ($svcPath)" $svcSnap $true
        }
    }
} catch {}

# 4. Known NRPT DNS rules
if (Get-Command Get-DnsClientNrptRule -ErrorAction SilentlyContinue) {
    try {
        foreach ($rule in @(Get-DnsClientNrptRule -ErrorAction Stop)) {
            $domains = @($rule.Namespace | ForEach-Object { [string]$_ })
            if ($rule.Comment -in $comments -and $domains.Count -eq 1 -and $domains[0] -in $oldDomains) {
                $label = "DNS-правило NRPT: $($domains[0]) ($($rule.Comment))"
                Add-Candidate 'nrpt' ([string]$rule.Name) $label (Rule-Snapshot $rule) $true
            }
        }
    } catch { [void]$warnings.Add('Не удалось проверить DNS-правила. Запустите проверку от имени администратора.') }
} else { [void]$warnings.Add('Проверка DNS-правил недоступна.') }

# 5. Proxy environment variables
foreach ($scopeInfo in @(
    @{ Scope = 'User'; Kind = 'env'; NeedsAdmin = $false; Prefix = 'Переменная пользователя' },
    @{ Scope = 'Machine'; Kind = 'env-machine'; NeedsAdmin = $true; Prefix = 'Системная переменная' }
)) {
    try {
        $envValue = [Environment]::GetEnvironmentVariable('AG_LS_PROXY', $scopeInfo.Scope)
        if ($envValue -ceq 'http://127.0.0.1:53129') {
            Add-Candidate $scopeInfo.Kind 'AG_LS_PROXY' "$($scopeInfo.Prefix) AG_LS_PROXY (127.0.0.1:53129)" $envValue $scopeInfo.NeedsAdmin
        }
    } catch { [void]$warnings.Add("Не удалось проверить переменную AG_LS_PROXY ($($scopeInfo.Scope)).") }
}

# 6. Marked ANTIGRAVITY-BYPASS-RUSSIA hosts block
try {
    if (Test-Path -LiteralPath $hosts -PathType Leaf) {
        $bytes = [IO.File]::ReadAllBytes($hosts)
        $text = [Text.Encoding]::GetEncoding(28591).GetString($bytes)
        $matches = [regex]::Matches($text, $blockPattern)
        if ($matches.Count -eq 1) {
            Add-Candidate 'hosts' 'hosts' 'Отмеченный блок ANTIGRAVITY-BYPASS-RUSSIA в hosts' (Get-FileSha256 $hosts) $true
        } elseif ($matches.Count -gt 1) {
            [void]$warnings.Add('Найдено несколько блоков ANTIGRAVITY-BYPASS-RUSSIA в hosts. Автоматическое изменение отключено.')
        }
    }
} catch { [void]$warnings.Add('Не удалось проверить файл hosts.') }

# 7. Dedicated legacy mod directories (AntigravityBypassRussia, AGUnlocker, AntigravityBypass, agy-unlock)
foreach ($entry in $knownModDirs) {
    $dirPath = $entry.Path
    if (-not (Test-Path -LiteralPath $dirPath -PathType Container)) { continue }
    if (Test-IsReparsePoint $dirPath) {
        [void]$warnings.Add("Папка $dirPath является ссылкой и пропущена в целях безопасности.")
        continue
    }
    try {
        $snap = Get-DirSnapshot $dirPath
        $hasDnsExe = Test-Path -LiteralPath (Join-Path $dirPath 'ag_dns.exe') -PathType Leaf
        $fileCount = @($snap.Split('|')[0])[0]
        $detail = if ($hasDnsExe) { "включая ag_dns.exe, файлов: $fileCount" } else { "файлов: $fileCount" }
        Add-Candidate 'dir' $dirPath "Папка $($entry.Tag) ($detail): $dirPath" $snap ([bool]$entry.NeedsAdmin)
    } catch {
        [void]$warnings.Add("Папку $dirPath оставлено без изменений; проверьте её вручную.")
    }
}

# 8. Detect explicit markers of third-party patchers safely (never delete unknown tools)
try {
    $regionFixBin = Join-Path $env:LOCALAPPDATA 'Programs\AntigravityRegionFix\bin'
    if (Test-Path -LiteralPath $regionFixBin -PathType Container) {
        foreach ($scriptFile in @(Get-ChildItem -LiteralPath $regionFixBin -File -ErrorAction SilentlyContinue)) {
            if ($scriptFile.Length -le 65536) {
                $content = [IO.File]::ReadAllText($scriptFile.FullName, [Text.Encoding]::UTF8)
                if ($content -match '# antigravity-region-fix launcher') {
                    [void]$warnings.Add("Обнаружен сторонний загрузчик antigravity-region-fix: $($scriptFile.FullName). Он не удаляется автоматически.")
                    break
                }
            }
        }
    }
} catch {}

if (-not [string]::IsNullOrWhiteSpace($AppPath)) {
    try {
        $srvDir = Join-Path $AppPath 'resources\bin'
        if (Test-Path -LiteralPath $srvDir -PathType Container) {
            $sidecars = @('language_server.exe.agybak', 'language_server.exe.pagy.json') | Where-Object { Test-Path -LiteralPath (Join-Path $srvDir $_) -PathType Leaf }
            if ($sidecars.Count -gt 0) {
                [void]$warnings.Add('Обнаружены файлы стороннего патча рядом с language_server.exe (' + ($sidecars -join ', ') + '). Если основной файл изменён, сначала восстановите оригинал прежним патчером.')
            }
        }
    } catch {}
}

if ($ReadOnly) {
    [pscustomobject]@{
        Administrator = $isAdmin
        Candidates = @($items | ForEach-Object { [pscustomobject]@{ Type = $_.Kind; Id = $_.Id; Label = $_.Label; NeedsAdmin = $_.NeedsAdmin } })
        Warnings = @($warnings)
    } | ConvertTo-Json -Depth 6
    return
}

$form = New-Object System.Windows.Forms.Form
$form.Text = 'Проверка и удаление старых модов и DNS-патчей Antigravity'
$form.StartPosition = 'CenterScreen'
$form.Size = New-Object System.Drawing.Size(780, 560)
$form.MinimumSize = New-Object System.Drawing.Size(780, 560)
$form.Font = New-Object System.Drawing.Font('Segoe UI', 9)

$note = New-Object System.Windows.Forms.Label
$note.Location = New-Object System.Drawing.Point(15, 14)
$note.Size = New-Object System.Drawing.Size(735, 62)
$note.Anchor = 'Top,Left,Right'
$note.Text = "Отметьте только те точно распознанные следы старых патчей Antigravity, которые хотите удалить.`r`nVPN-клиенты и неизвестные системные настройки не затрагиваются. Перед удалением создаются резервные копии."
$form.Controls.Add($note)

$list = New-Object System.Windows.Forms.CheckedListBox
$list.Location = New-Object System.Drawing.Point(15, 82)
$list.Size = New-Object System.Drawing.Size(735, 290)
$list.Anchor = 'Top,Bottom,Left,Right'
$list.CheckOnClick = $true
$list.HorizontalScrollbar = $true
foreach ($item in $items) {
    $suffix = if ($item.NeedsAdmin -and !$isAdmin) { ' [нужны права администратора]' } else { '' }
    $checked = ($AutoSelect -and $item.Kind -ne 'process-unverified' -and ($isAdmin -or -not $item.NeedsAdmin))
    [void]$list.Items.Add(($item.Label + $suffix), $checked)
}
$form.Controls.Add($list)

$status = New-Object System.Windows.Forms.Label
$status.Location = New-Object System.Drawing.Point(15, 382)
$status.Size = New-Object System.Drawing.Size(735, 58)
$status.Anchor = 'Bottom,Left,Right'
$status.Text = if ($items.Count -eq 0) {
    'Известные следы старых модов и DNS-патчей не найдены.'
} elseif ($AutoSelect) {
    "Найдено компонентов: $($items.Count). Доступные проверенные элементы отмечены — проверьте список и подтвердите удаление."
} else {
    "Найдено компонентов: $($items.Count). По умолчанию ничего не отмечено."
}
if ($warnings.Count) { $status.Text += ' ' + ($warnings -join ' ') }
$form.Controls.Add($status)

$apply = New-Object System.Windows.Forms.Button
$apply.Location = New-Object System.Drawing.Point(15, 456)
$apply.Size = New-Object System.Drawing.Size(185, 38)
$apply.Anchor = 'Bottom,Left'
$apply.Text = 'Удалить выбранное'
$form.Controls.Add($apply)

$selectAllBtn = New-Object System.Windows.Forms.Button
$selectAllBtn.Location = New-Object System.Drawing.Point(210, 456)
$selectAllBtn.Size = New-Object System.Drawing.Size(155, 38)
$selectAllBtn.Anchor = 'Bottom,Left'
$selectAllBtn.Text = 'Выбрать доступные'
$selectAllBtn.Enabled = ($items.Count -gt 0)
$selectAllBtn.Add_Click({
    for ($i = 0; $i -lt $items.Count; $i++) {
        $it = $items[$i]
        if ($it.Kind -ne 'process-unverified' -and ($isAdmin -or -not $it.NeedsAdmin)) {
            $list.SetItemChecked($i, $true)
        }
    }
})
$form.Controls.Add($selectAllBtn)

$cancel = New-Object System.Windows.Forms.Button
$cancel.Location = New-Object System.Drawing.Point(375, 456)
$cancel.Size = New-Object System.Drawing.Size(120, 38)
$cancel.Anchor = 'Bottom,Left'
$cancel.Text = 'Закрыть'
$cancel.Add_Click({ $form.Close() })
$form.Controls.Add($cancel)

if (-not $isAdmin -and @($items | Where-Object { $_.NeedsAdmin }).Count -gt 0) {
    $elevate = New-Object System.Windows.Forms.Button
    $elevate.Location = New-Object System.Drawing.Point(505, 456)
    $elevate.Size = New-Object System.Drawing.Size(245, 38)
    $elevate.Anchor = 'Bottom,Left'
    $elevate.Text = 'Перезапустить от администратора'
    $elevate.Add_Click({
        try {
            $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
            if ($AutoSelect) { $argList += '-AutoSelect' }
            if (-not [string]::IsNullOrWhiteSpace($AppPath)) { $argList += @('-AppPath', "`"$AppPath`"") }
            Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Verb RunAs
            $form.Close()
        } catch {}
    })
    $form.Controls.Add($elevate)
}

function Get-KindPriority([string]$Kind) {
    switch ($Kind) {
        'process' { return 1 }
        'service' { return 2 }
        'task'    { return 3 }
        'dir'     { return 4 }
        'file'    { return 4 }
        'nrpt'    { return 5 }
        'hosts'   { return 6 }
        default   { return 7 }
    }
}

$apply.Add_Click({
    try {
        $selected = @($list.CheckedIndices | ForEach-Object { $items[[int]$_] } | Sort-Object { Get-KindPriority $_.Kind })
        if (!$selected.Count) { throw 'Сначала отметьте нужные компоненты.' }
        if (@($selected | Where-Object { $_.Kind -eq 'process-unverified' }).Count -gt 0 -or
            (!$isAdmin -and @($selected | Where-Object NeedsAdmin).Count -gt 0)) {
            throw 'Для проверки пути запущенного ag_dns.exe и удаления системных компонентов нажмите «Перезапустить от администратора».'
        }

        $description = ($selected | ForEach-Object { '• ' + $_.Label }) -join [Environment]::NewLine
        $message = "Подтвердите удаление выбранных старых компонентов Antigravity.`r`nОстановка ag_dns.exe и удаление правил может изменить сетевую маршрутизацию для доменов Antigravity. Перед удалением создаются резервные копии.`r`n`r`n$description"
        if ([System.Windows.Forms.MessageBox]::Show($form, $message, 'Подтверждение удаления', 'YesNo', 'Warning') -ne [System.Windows.Forms.DialogResult]::Yes) { return }

        $apply.Enabled = $false
        $selectAllBtn.Enabled = $false
        $form.UseWaitCursor = $true
        $backupDir = Join-Path $env:LOCALAPPDATA ('Antigravity-RU-Patcher\conflicts-backup\' + [DateTime]::Now.ToString('yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N'))
        New-Item -Path $backupDir -ItemType Directory -Force | Out-Null

        $removed = New-Object System.Collections.ArrayList
        $errors = New-Object System.Collections.ArrayList
        $flushDns = $false
        $counter = 0

        foreach ($item in $selected) {
            $counter++
            try {
                switch ($item.Kind) {
                    'process' {
                        $pidInt = [int]$item.Id
                        $live = @(Get-Win32Processes "ProcessId = $pidInt") | Select-Object -First 1
                        if (-not $live) {
                            # Process already exited before deletion
                            break
                        }
                        $liveExe = Normalize-FullPath ([string]$live.ExecutablePath)
                        if ([string]::IsNullOrWhiteSpace($liveExe) -or -not ($liveExe.Equals($item.Snapshot, [StringComparison]::OrdinalIgnoreCase)) -or -not (Test-KnownHelperPath $liveExe)) {
                            throw 'Путь процесса изменился или не принадлежит известному моду Antigravity.'
                        }
                        @{ ProcessId = $pidInt; ExecutablePath = $liveExe; CommandLine = [string]$live.CommandLine } | Export-Clixml -LiteralPath (Join-Path $backupDir ("process-{0}.clixml" -f $counter)) -ErrorAction Stop
                        Stop-Process -Id $pidInt -Force -ErrorAction Stop
                        for ($w = 0; $w -lt 30; $w++) {
                            if (-not (Get-Process -Id $pidInt -ErrorAction SilentlyContinue)) { break }
                            Start-Sleep -Milliseconds 100
                        }
                        if (Get-Process -Id $pidInt -ErrorAction SilentlyContinue) {
                            throw "Процесс ag_dns.exe (PID $pidInt) не завершился вовремя."
                        }
                    }
                    'service' {
                        $svcs = if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
                            Get-CimInstance Win32_Service -Filter ("Name = '" + $item.Id.Replace("'", "''") + "'") -ErrorAction Stop
                        } else {
                            Get-WmiObject Win32_Service -Filter ("Name = '" + $item.Id.Replace("'", "''") + "'") -ErrorAction Stop
                        }
                        $currentSvc = @($svcs) | Select-Object -First 1
                        if (!$currentSvc -or -not (Test-KnownHelperPath ([string]$currentSvc.PathName))) {
                            throw 'Параметры службы изменились после проверки.'
                        }
                        $currentSvc | Export-Clixml -LiteralPath (Join-Path $backupDir ("service-{0}.clixml" -f $counter)) -Depth 4 -ErrorAction Stop
                        if ([string]$currentSvc.State -eq 'Running') {
                            Stop-Service -Name $item.Id -Force -ErrorAction SilentlyContinue
                            Start-Sleep -Milliseconds 500
                        }
                        $scOut = & sc.exe delete $item.Id 2>&1
                        if ($LASTEXITCODE -ne 0) {
                            throw ("Не удалось удалить службу: " + ($scOut | Out-String).Trim())
                        }
                    }
                    'task' {
                        $parts = $item.Id.Split('|', 2)
                        $tPath = if ($parts.Count -eq 2 -and -not [string]::IsNullOrWhiteSpace($parts[0])) { $parts[0] } else { '\' }
                        $tName = if ($parts.Count -eq 2) { $parts[1] } else { $item.Id }
                        $current = Get-ScheduledTask -TaskName $tName -TaskPath $tPath -ErrorAction Stop
                        $validExec = $false
                        foreach ($act in @($current.Actions)) {
                            if ($act -and $act.Execute -and (Test-KnownHelperPath ([string]$act.Execute))) { $validExec = $true; break }
                        }
                        if (-not $validExec) { throw 'Действие задания изменилось после проверки.' }
                        $xml = Export-ScheduledTask -TaskName $tName -TaskPath $tPath -ErrorAction Stop
                        if ($xml -cne $item.Snapshot) { throw 'Задание изменилось после проверки.' }
                        [IO.File]::WriteAllText((Join-Path $backupDir ("task-{0}.xml" -f $counter)), $xml, (New-Object Text.UTF8Encoding($true)))
                        Unregister-ScheduledTask -TaskName $tName -TaskPath $tPath -Confirm:$false -ErrorAction Stop
                    }
                    'nrpt' {
                        $current = Get-DnsClientNrptRule -Name $item.Id -ErrorAction Stop
                        if ((Rule-Snapshot $current) -cne $item.Snapshot) { throw 'DNS-правило изменилось после проверки.' }
                        $current | Export-Clixml -LiteralPath (Join-Path $backupDir ("nrpt-{0}.clixml" -f $counter)) -Depth 8 -ErrorAction Stop
                        Remove-DnsClientNrptRule -Name $item.Id -Force -ErrorAction Stop
                        $flushDns = $true
                    }
                    'env' {
                        $current = [Environment]::GetEnvironmentVariable($item.Id, 'User')
                        if ($current -cne $item.Snapshot) { throw 'Значение переменной изменилось после проверки.' }
                        @{ Scope = 'User'; Name = $item.Id; Value = $current } | Export-Clixml -LiteralPath (Join-Path $backupDir ("env-{0}.clixml" -f $counter)) -ErrorAction Stop
                        [Environment]::SetEnvironmentVariable($item.Id, $null, 'User')
                    }
                    'env-machine' {
                        $current = [Environment]::GetEnvironmentVariable($item.Id, 'Machine')
                        if ($current -cne $item.Snapshot) { throw 'Значение переменной изменилось после проверки.' }
                        @{ Scope = 'Machine'; Name = $item.Id; Value = $current } | Export-Clixml -LiteralPath (Join-Path $backupDir ("env-machine-{0}.clixml" -f $counter)) -ErrorAction Stop
                        [Environment]::SetEnvironmentVariable($item.Id, $null, 'Machine')
                    }
                    'hosts' {
                        if ((Get-FileSha256 $hosts) -cne $item.Snapshot) { throw 'Файл hosts изменился после проверки.' }
                        Copy-Item -LiteralPath $hosts -Destination (Join-Path $backupDir 'hosts.original') -ErrorAction Stop
                        $bytes = [IO.File]::ReadAllBytes($hosts)
                        $encoding = [Text.Encoding]::GetEncoding(28591)
                        $text = $encoding.GetString($bytes)
                        if ([regex]::Matches($text, $blockPattern).Count -ne 1) { throw 'Содержимое блока hosts изменилось.' }
                        $edited = (New-Object regex($blockPattern)).Replace($text, '', 1)
                        $temp = Join-Path (Split-Path -Parent $hosts) ('.antigravity-hosts-' + [guid]::NewGuid().ToString('N') + '.tmp')
                        try {
                            [IO.File]::WriteAllBytes($temp, $encoding.GetBytes($edited))
                            if ((Get-FileSha256 $hosts) -cne $item.Snapshot) { throw 'Файл hosts изменился во время подготовки.' }
                            [IO.File]::Replace($temp, $hosts, [NullString]::Value)
                        } finally {
                            if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue }
                        }
                        $flushDns = $true
                    }
                    'dir' {
                        if (Test-IsReparsePoint $item.Id) { throw 'Папка является ссылкой; удаление отменено.' }
                        $dirNorm = Normalize-FullPath $item.Id
                        $prefix = $dirNorm + '\'
                        $hasExeInDir = Test-Path -LiteralPath (Join-Path $dirNorm 'ag_dns.exe') -PathType Leaf
                        $locking = @(Get-Win32Processes "Name = 'ag_dns.exe'" | Where-Object {
                            if ($_.ExecutablePath) {
                                $ep = Normalize-FullPath ([string]$_.ExecutablePath)
                                return $ep.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
                            }
                            return $hasExeInDir
                        })
                        if ($locking.Count -gt 0) {
                            throw 'Процесс ag_dns.exe всё ещё запущен из этой папки. Отметьте процесс для остановки и повторите.'
                        }
                        if ((Get-DirSnapshot $item.Id) -cne $item.Snapshot) { throw 'Содержимое папки изменилось после проверки.' }
                        $leaf = Split-Path -Leaf $item.Id
                        $dirBackup = Join-Path $backupDir ("dir-{0}-{1}" -f $counter, $leaf)
                        Copy-Item -LiteralPath $item.Id -Destination $dirBackup -Recurse -Force -ErrorAction Stop
                        Remove-Item -LiteralPath $item.Id -Recurse -Force -ErrorAction Stop
                    }
                    'file' {
                        $runningHelper = @(Get-Win32Processes "Name = 'ag_dns.exe'" | Where-Object {
                            $_.ExecutablePath -and ((Normalize-FullPath ([string]$_.ExecutablePath)) -ieq $item.Id)
                        })
                        if ($runningHelper.Count -gt 0) {
                            throw 'Процесс ag_dns.exe сейчас запущен. Сначала остановите процесс.'
                        }
                        if ((Get-FileSha256 $item.Id) -cne $item.Snapshot) { throw 'Файл изменился после проверки.' }
                        Copy-Item -LiteralPath $item.Id -Destination (Join-Path $backupDir 'ag_dns.exe.backup') -ErrorAction Stop
                        Remove-Item -LiteralPath $item.Id -Force -ErrorAction Stop
                    }
                }
                [void]$removed.Add($item.Label)
            } catch {
                [void]$errors.Add(($item.Label + ': ' + $_.Exception.Message))
            }
        }

        if ($flushDns) {
            try {
                if (Get-Command Clear-DnsClientCache -ErrorAction SilentlyContinue) { Clear-DnsClientCache -ErrorAction SilentlyContinue }
                else { & ipconfig /flushdns | Out-Null }
            } catch {}
        }

        $readmeRestore = @(
            'Резервные копии удалённых компонентов Antigravity',
            ('Дата: ' + (Get-Date).ToString('o')),
            '',
            'Файлы в этой папке:',
            '- hosts.original -> исходная копия %SystemRoot%\System32\drivers\etc\hosts',
            '- process-*.clixml -> сведения об остановленном процессе ag_dns.exe',
            '- service-*.clixml -> сведения об удалённой службе Windows',
            '- task-*.xml -> экспорт заданий планировщика (Register-ScheduledTask)',
            '- nrpt-*.clixml -> параметры правил DNS NRPT (Import-Clixml)',
            '- env-*.clixml -> значения переменных среды AG_LS_PROXY',
            '- dir-* -> полные копии удалённых папок модов (AntigravityBypassRussia / AGUnlocker / AntigravityBypass / agy-unlock)'
        ) -join "`r`n"
        [IO.File]::WriteAllText((Join-Path $backupDir 'README-RESTORE.txt'), $readmeRestore, (New-Object Text.UTF8Encoding($true)))
        @{ Removed = @($removed); Errors = @($errors); Created = (Get-Date).ToString('o') } | Export-Clixml -LiteralPath (Join-Path $backupDir 'result.clixml') -Depth 5

        $resultMsg = "Удалено: $($removed.Count). Ошибок: $($errors.Count).`r`nРезервные копии сохранены в: $backupDir"
        if ($errors.Count) { $resultMsg += "`r`n`r`n" + ($errors -join "`r`n") }
        [void][System.Windows.Forms.MessageBox]::Show($form, $resultMsg, 'Результат', 'OK', 'Information')
        $form.Close()
    } catch {
        [void][System.Windows.Forms.MessageBox]::Show($form, $_.Exception.Message, 'Изменения не выполнены', 'OK', 'Warning')
    } finally {
        $form.UseWaitCursor = $false
        $apply.Enabled = $true
        $selectAllBtn.Enabled = ($items.Count -gt 0)
    }
})

[void]$form.ShowDialog()
