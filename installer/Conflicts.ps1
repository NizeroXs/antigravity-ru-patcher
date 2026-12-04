param(
    [switch]$ReadOnly,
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

$oldTasks = @('AG Unlocker DNS', 'AG Unlocker Watchdog')
$helper = [IO.Path]::GetFullPath((Join-Path $env:ProgramData 'AGUnlocker\ag_dns.exe'))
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
    $expectedArguments = switch ($Name) {
        'AG Unlocker DNS' { '--dns-forwarder' }
        'AG Unlocker Watchdog' { '--watchdog' }
        default { return $false }
    }
    try { return ([IO.Path]::GetFullPath([string]$Task.Actions[0].Execute) -ieq $helper -and [string]$Task.Actions[0].Arguments -ceq $expectedArguments) }
    catch { return $false }
}

function Rule-Snapshot($Rule) {
    return (@{
        Name = [string]$Rule.Name
        Comment = [string]$Rule.Comment
        Namespace = @($Rule.Namespace | ForEach-Object { [string]$_ })
        NameServers = @($Rule.NameServers | ForEach-Object { [string]$_ })
    } | ConvertTo-Json -Compress -Depth 5)
}

if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) {
    foreach ($name in $oldTasks) {
        try {
            $task = Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
            if (Task-Matches $task $name) {
                $xml = Export-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction Stop
                Add-Candidate 'task' $name "Задание планировщика: $name" $xml $true
            }
        } catch { [void]$warnings.Add("Не удалось проверить задание $name.") }
    }
} else { [void]$warnings.Add('Проверка заданий планировщика недоступна.') }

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

if (Test-Path -LiteralPath $helper -PathType Leaf) {
    try {
        Add-Candidate 'file' $helper "Исполняемый файл AG Unlocker: $helper" (Get-FileSha256 $helper) $true
    } catch {
        [void]$warnings.Add("Файл $helper оставлен на месте; его необходимо проверить отдельно.")
    }
}

try {
    $procs = if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        Get-CimInstance Win32_Process -Filter "Name = 'ag_dns.exe'" -ErrorAction Stop
    } else {
        Get-WmiObject Win32_Process -Filter "Name = 'ag_dns.exe'" -ErrorAction Stop
    }
    foreach ($process in @($procs)) {
        if (!$process) { continue }
        if ($process.ExecutablePath -and [IO.Path]::GetFullPath([string]$process.ExecutablePath) -ieq $helper) {
            [void]$warnings.Add("Процесс AGUnlocker запущен (PID $($process.ProcessId)); он не будет остановлен автоматически.")
        } elseif (!$process.ExecutablePath) {
            [void]$warnings.Add('Найден процесс ag_dns.exe, но его путь недоступен. Он не будет остановлен автоматически.')
        }
    }
} catch { [void]$warnings.Add('Не удалось проверить запущенный процесс ag_dns.exe.') }

# Detect explicit markers of third-party patchers safely (never delete unknown tools)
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
$form.Text = 'Проверка старых модов и DNS-патчей Antigravity'
$form.StartPosition = 'CenterScreen'
$form.Size = New-Object System.Drawing.Size(760, 540)
$form.MinimumSize = New-Object System.Drawing.Size(760, 540)
$form.Font = New-Object System.Drawing.Font('Segoe UI', 9)

$note = New-Object System.Windows.Forms.Label
$note.Location = New-Object System.Drawing.Point(15, 14)
$note.Size = New-Object System.Drawing.Size(715, 56)
$note.Anchor = 'Top,Left,Right'
$note.Text = "Отметьте только те точно распознанные следы старых патчей Antigravity, которые хотите удалить.`r`nVPN-клиенты и неизвестные системные настройки не затрагиваются. Перед удалением создаются резервные копии."
$form.Controls.Add($note)

$list = New-Object System.Windows.Forms.CheckedListBox
$list.Location = New-Object System.Drawing.Point(15, 76)
$list.Size = New-Object System.Drawing.Size(715, 290)
$list.Anchor = 'Top,Bottom,Left,Right'
$list.CheckOnClick = $true
$list.HorizontalScrollbar = $true
foreach ($item in $items) {
    $suffix = if ($item.NeedsAdmin -and !$isAdmin) { ' [нужны права администратора]' } else { '' }
    [void]$list.Items.Add($item.Label + $suffix, $false)
}
$form.Controls.Add($list)

$status = New-Object System.Windows.Forms.Label
$status.Location = New-Object System.Drawing.Point(15, 376)
$status.Size = New-Object System.Drawing.Size(715, 52)
$status.Anchor = 'Bottom,Left,Right'
$status.Text = if ($items.Count -eq 0) { 'Известные следы старых модов и DNS-патчей не найдены.' } else { "Найдено элементов: $($items.Count). По умолчанию ничего не отмечено." }
if ($warnings.Count) { $status.Text += ' ' + ($warnings -join ' ') }
$form.Controls.Add($status)

$form.Add_Shown({
    if ($warnings.Count) {
        [void][System.Windows.Forms.MessageBox]::Show($form, ($warnings -join [Environment]::NewLine), 'Дополнительная информация', 'OK', 'Information')
    }
})

$apply = New-Object System.Windows.Forms.Button
$apply.Location = New-Object System.Drawing.Point(15, 440)
$apply.Size = New-Object System.Drawing.Size(210, 38)
$apply.Anchor = 'Bottom,Left'
$apply.Text = 'Удалить выбранное'
$form.Controls.Add($apply)

$cancel = New-Object System.Windows.Forms.Button
$cancel.Location = New-Object System.Drawing.Point(240, 440)
$cancel.Size = New-Object System.Drawing.Size(140, 38)
$cancel.Anchor = 'Bottom,Left'
$cancel.Text = 'Закрыть'
$cancel.Add_Click({ $form.Close() })
$form.Controls.Add($cancel)

if (-not $isAdmin -and @($items | Where-Object { $_.NeedsAdmin }).Count -gt 0) {
    $elevate = New-Object System.Windows.Forms.Button
    $elevate.Location = New-Object System.Drawing.Point(395, 440)
    $elevate.Size = New-Object System.Drawing.Size(230, 38)
    $elevate.Anchor = 'Bottom,Left'
    $elevate.Text = 'Перезапустить от администратора'
    $elevate.Add_Click({
        try {
            $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
            if (-not [string]::IsNullOrWhiteSpace($AppPath)) { $argList += @('-AppPath', "`"$AppPath`"") }
            Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Verb RunAs
            $form.Close()
        } catch {}
    })
    $form.Controls.Add($elevate)
}

$apply.Add_Click({
    try {
        $selected = @($list.CheckedIndices | ForEach-Object { $items[[int]$_] })
        if (!$selected.Count) { throw 'Сначала отметьте нужные компоненты.' }
        if (!$isAdmin -and @($selected | Where-Object NeedsAdmin).Count) { throw 'Для удаления выбранных DNS-правил, заданий, файлов или hosts перезапустите проверку от имени администратора.' }
        $description = ($selected | ForEach-Object { '• ' + $_.Label }) -join [Environment]::NewLine
        $message = "Подтвердите удаление выбранных старых компонентов Antigravity.`r`nЭто может изменить сетевую маршрутизацию и DNS для доменов Antigravity. Перед удалением будут созданы резервные копии.`r`n`r`n$description"
        if ([System.Windows.Forms.MessageBox]::Show($form, $message, 'Подтверждение удаления', 'YesNo', 'Warning') -ne [System.Windows.Forms.DialogResult]::Yes) { return }

        $apply.Enabled = $false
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
                    'task' {
                        $current = Get-ScheduledTask -TaskName $item.Id -TaskPath '\' -ErrorAction Stop
                        if (!(Task-Matches $current $item.Id)) { throw 'Действие задания изменилось после проверки.' }
                        $xml = Export-ScheduledTask -TaskName $item.Id -TaskPath '\' -ErrorAction Stop
                        if ($xml -cne $item.Snapshot) { throw 'Задание изменилось после проверки.' }
                        [IO.File]::WriteAllText((Join-Path $backupDir ("task-{0}.xml" -f $counter)), $xml, (New-Object Text.UTF8Encoding($true)))
                        Unregister-ScheduledTask -TaskName $item.Id -TaskPath '\' -Confirm:$false -ErrorAction Stop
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
                    'file' {
                        $runningHelper = @(Get-CimInstance Win32_Process -Filter "Name = 'ag_dns.exe'" -ErrorAction SilentlyContinue | Where-Object {
                            $_.ExecutablePath -and ([IO.Path]::GetFullPath([string]$_.ExecutablePath) -ieq $item.Id)
                        })
                        if ($runningHelper.Count -gt 0) {
                            throw 'Процесс ag_dns.exe сейчас запущен. Закройте его вручную и повторите.'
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
            '- task-*.xml -> экспорт заданий планировщика (Register-ScheduledTask)',
            '- nrpt-*.clixml -> параметры правил DNS NRPT (Import-Clixml)',
            '- env-*.clixml -> значения переменных среды AG_LS_PROXY',
            '- ag_dns.exe.backup -> копия удалённого исполняемого файла AGUnlocker'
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
    }
})

[void]$form.ShowDialog()
