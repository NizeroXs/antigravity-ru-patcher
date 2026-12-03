param([switch]$WithRussian, [switch]$NoGui)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
public static class RegionPatch {
    public static int Apply(byte[] data) {
        byte[] source = System.Text.Encoding.ASCII.GetBytes("ineligible");
        byte[] target = System.Text.Encoding.ASCII.GetBytes("inexigible");
        int count = 0;
        for (int i = 0; i <= data.Length - source.Length; i++) {
            if (data[i] != source[0]) continue;
            int j = 1;
            while (j < source.Length && data[i + j] == source[j]) j++;
            if (j != source.Length) continue;
            Buffer.BlockCopy(target, 0, data, i, target.Length);
            count++;
            i += source.Length - 1;
        }
        return count;
    }
}
'@
$app = Join-Path $env:LOCALAPPDATA 'Programs\Antigravity'
$asar = Join-Path $app 'resources\app.asar'
$server = Join-Path $app 'resources\bin\language_server.exe'
$backup = Join-Path $env:LOCALAPPDATA 'Antigravity-RU-Patcher\backups\2.37.0'
$regionOriginal = '777e6d1cce5c93a9802d6dd47d708e330bbe1526cbc0b6a57db2b3cc0bf3023c'
$regionPatched = '6c229d0fd12f0bd97fa5d99324d1f95573ac8ed17a62746ec0731c538aff19f2'
$asarOriginal = '7781b2aa00300902a2a3e2e5f6722eedc32216c290f426b47b767c7ce8c08e5f'
$asarRussian = '6ee2b11b230b67a5284b4c4b7d21e72fb7013f507a9c06f12a0881209ba730e3'

function Hash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Check-App {
    $exe = Join-Path $app 'Antigravity.exe'
    if (!(Test-Path -LiteralPath $exe) -or !(Test-Path -LiteralPath $server) -or !(Test-Path -LiteralPath $asar)) { throw 'Не найдена стандартная установка Antigravity в профиле Windows.' }
    $info = (Get-Item -LiteralPath $exe).VersionInfo
    $v = '{0}.{1}.{2}' -f $info.ProductMajorPart,$info.ProductMinorPart,$info.ProductBuildPart
    if ($v -ne '2.37.0') { throw "Этот выпуск предназначен для Antigravity 2.37.0. Найдена версия $v." }
    if (Get-Process -Name Antigravity,language_server -ErrorAction SilentlyContinue) { throw 'Закройте Antigravity и нажмите кнопку ещё раз.' }
}
function Save-Original([string]$Path, [string]$Destination, [string]$Expected) {
    if (!(Test-Path -LiteralPath $Destination)) {
        if ((Hash $Path) -ne $Expected) { throw 'Оригинал для отката не найден. Переустановите Antigravity и повторите.' }
        Copy-Item -LiteralPath $Path -Destination $Destination
    }
    if ((Hash $Destination) -ne $Expected) { throw 'Резервная копия не прошла проверку.' }
}
function Replace-File([string]$Source, [string]$Destination) {
    $temp = Join-Path (Split-Path -Parent $Destination) ([guid]::NewGuid().ToString() + '.tmp')
    try { [IO.File]::Copy($Source,$temp,$false); [IO.File]::Replace($temp,$Destination,[NullString]::Value) }
    finally { if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue } }
}
function Remove-Work([string]$Path) {
    $resolved = [IO.Path]::GetFullPath($Path).TrimEnd([IO.Path]::DirectorySeparatorChar)
    $tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd([IO.Path]::DirectorySeparatorChar)
    if ([IO.Path]::GetDirectoryName($resolved) -ne $tempRoot) { throw 'Временная папка находится вне допустимого каталога.' }
    if (!(Test-Path -LiteralPath $resolved -PathType Container)) { return }
    $name = [IO.Path]::GetFileName($resolved)
    if ($name -notmatch '^agy-(ru|restore)-[0-9a-f-]{36}$') { throw 'Неожиданное имя временной папки.' }
    Remove-Item -LiteralPath $resolved -Recurse -Force -ErrorAction SilentlyContinue
}
function Apply-Patch {
    Check-App
    $currentRegion = Hash $server
    if ($currentRegion -notin @($regionOriginal,$regionPatched)) { throw 'Региональный компонент отличается от проверенной версии 2.37.0.' }
    $currentAsar = Hash $asar
    if ($WithRussian -and $currentAsar -notin @($asarOriginal,$asarRussian)) { throw 'Файл интерфейса отличается от проверенной версии 2.37.0.' }
    New-Item -ItemType Directory -Force -Path $backup | Out-Null
    $originalServer = Join-Path $backup 'language_server.original'
    Save-Original $server $originalServer $regionOriginal
    if ($WithRussian) { Save-Original $asar (Join-Path $backup 'app.asar.original') $asarOriginal }
    $work = Join-Path ([IO.Path]::GetTempPath()) ('agy-ru-' + [guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        $stagedServer = Join-Path $work 'language_server.patched'
        $data = [IO.File]::ReadAllBytes($originalServer)
        $count = [RegionPatch]::Apply($data)
        if ($count -ne 23) { throw 'Региональный компонент не прошёл проверку.' }
        [IO.File]::WriteAllBytes($stagedServer,$data)
        if ((Hash $stagedServer) -ne $regionPatched) { throw 'Результат патча не прошёл проверку.' }
        if ($WithRussian) {
            $localizer = Join-Path $work 'localization'
            Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'localization') -Destination $localizer -Recurse
            $fakeApp = Join-Path $work 'app'
            New-Item -ItemType Directory -Force -Path (Join-Path $fakeApp 'resources') | Out-Null
            Copy-Item -LiteralPath (Join-Path $backup 'app.asar.original') -Destination (Join-Path $fakeApp 'resources\app.asar')
            & (Join-Path $PSScriptRoot 'runtime\node.exe') (Join-Path $localizer 'localize.cjs') build $fakeApp | Out-Null
            if ($LASTEXITCODE -ne 0) { throw 'Не удалось подготовить русский перевод.' }
            $stagedAsar = Join-Path $localizer 'backups\2.37.0\app.asar.preview'
            if ((Hash $stagedAsar) -ne $asarRussian) { throw 'Результат перевода не прошёл проверку.' }
        }
        if ((Hash $server) -ne $currentRegion -or (Hash $asar) -ne $currentAsar) { throw 'Файлы программы изменились. Повторите установку.' }
        $rollbackServer = Join-Path $work 'server.rollback'
        Copy-Item -LiteralPath $server -Destination $rollbackServer
        if ($WithRussian) { Copy-Item -LiteralPath $asar -Destination (Join-Path $work 'asar.rollback') }
        try {
            if ($WithRussian -and $currentAsar -ne $asarRussian) { Replace-File $stagedAsar $asar }
            if ($currentRegion -ne $regionPatched) { Replace-File $stagedServer $server }
        } catch {
            if ($WithRussian) { Replace-File (Join-Path $work 'asar.rollback') $asar }
            Replace-File $rollbackServer $server
            throw
        }
    } finally { Remove-Work $work }
    if ($WithRussian) { return 'Патч и русский перевод установлены. Откройте Antigravity.' }
    return 'Патч установлен. Откройте Antigravity.'
}
function Restore-Patch {
    Check-App
    $s = Hash $server
    if ($s -notin @($regionOriginal,$regionPatched)) { throw 'Региональный компонент отличается от проверенной версии.' }
    $a = Hash $asar
    if ($WithRussian -and $a -notin @($asarOriginal,$asarRussian)) { throw 'Файл интерфейса отличается от проверенной версии.' }
    $savedServer = Join-Path $backup 'language_server.original'
    if (!(Test-Path -LiteralPath $savedServer) -or (Hash $savedServer) -ne $regionOriginal) { throw 'Исходный региональный компонент не найден.' }
    $savedAsar = Join-Path $backup 'app.asar.original'
    if ($WithRussian -and (!(Test-Path -LiteralPath $savedAsar) -or (Hash $savedAsar) -ne $asarOriginal)) { throw 'Исходный интерфейс не найден.' }
    $work = Join-Path ([IO.Path]::GetTempPath()) ('agy-restore-' + [guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Copy-Item -LiteralPath $server -Destination (Join-Path $work 'server')
        if ($WithRussian) { Copy-Item -LiteralPath $asar -Destination (Join-Path $work 'asar') }
        try {
            if ($WithRussian -and $a -ne $asarOriginal) { Replace-File $savedAsar $asar }
            if ($s -ne $regionOriginal) { Replace-File $savedServer $server }
        } catch {
            if ($WithRussian) { Replace-File (Join-Path $work 'asar') $asar }
            Replace-File (Join-Path $work 'server') $server
            throw
        }
    } finally { Remove-Work $work }
    return 'Исходные файлы восстановлены.'
}
if ($NoGui) { return }
$form = New-Object System.Windows.Forms.Form
$form.Text = 'Патчер Antigravity 2.37.0'
$form.StartPosition = 'CenterScreen'
$form.ClientSize = New-Object System.Drawing.Size(490,150)
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.Font = New-Object System.Drawing.Font('Segoe UI',10)
$label = New-Object System.Windows.Forms.Label
$label.AutoSize = $true
$label.Location = New-Object System.Drawing.Point(20,20)
$label.Text = 'Закройте Antigravity. Нажмите нужную кнопку.'
$form.Controls.Add($label)
$install = New-Object System.Windows.Forms.Button
$install.Location = New-Object System.Drawing.Point(20,75)
$install.Size = New-Object System.Drawing.Size(210,42)
$install.Text = 'УСТАНОВИТЬ'
$restore = New-Object System.Windows.Forms.Button
$restore.Location = New-Object System.Drawing.Point(245,75)
$restore.Size = New-Object System.Drawing.Size(225,42)
$restore.Text = 'ВОССТАНОВИТЬ'
$form.Controls.Add($install)
$form.Controls.Add($restore)
function Run-Action([bool]$Rollback) {
    $install.Enabled = $false
    $restore.Enabled = $false
    $form.UseWaitCursor = $true
    try {
        $result = if ($Rollback) { Restore-Patch } else { Apply-Patch }
        [void][System.Windows.Forms.MessageBox]::Show($form,$result,'Готово','OK','Information')
    } catch { [void][System.Windows.Forms.MessageBox]::Show($form,$_.Exception.Message,'Не удалось выполнить действие','OK','Warning') }
    finally { $form.UseWaitCursor = $false; $install.Enabled = $true; $restore.Enabled = $true }
}
$install.Add_Click({ Run-Action $false })
$restore.Add_Click({ Run-Action $true })
[void]$form.ShowDialog()
