<#
.SYNOPSIS
  Проверяет, готов ли ПК к работе с REDLINE. Ничего не устанавливает и не меняет.
.EXAMPLE
  powershell -ExecutionPolicy RemoteSigned -File Tools\CheckEnvironment.ps1
#>
[CmdletBinding()]
param([int]$RequiredFreeGb = 60)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$results = New-Object System.Collections.Generic.List[object]

function Add-Result([string]$Name, [string]$Status, [string]$Detail) {
    $results.Add([pscustomobject]@{ Компонент = $Name; Статус = $Status; Подробности = $Detail })
}

function Get-ToolVersion([string]$Command, [string[]]$Arguments) {
    $tool = Get-Command $Command -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    # Ярлык Microsoft Store открывает магазин и не является установленным Python.
    if (-not $tool -or $tool.Source -like '*\WindowsApps\python*') { return $null }
    try {
        $text = (& $tool.Source @Arguments 2>&1 | Select-Object -First 1 | Out-String).Trim()
        if ($text -match '\d+(\.\d+)+') { return [version]$Matches[0] }
    }
    catch { Write-Verbose "$Command : $_" }
    return $null
}

function Test-Tool([string]$Name, [string]$Command, [string[]]$Arguments, [version]$Minimum, [bool]$Required, [string]$Purpose) {
    $version = Get-ToolVersion $Command $Arguments
    $missing = if ($Required) { 'НЕТ' } else { 'НЕОБЯЗАТЕЛЬНО' }
    if (-not $version) { Add-Result $Name $missing "Не найден. $Purpose" }
    elseif ($version -lt $Minimum) { Add-Result $Name 'СТАРАЯ ВЕРСИЯ' "$version, нужна от $Minimum. $Purpose" }
    else { Add-Result $Name 'OK' "$version" }
}

function Get-UnityEditors {
    $roots = @()
    if ($env:ProgramFiles) { $roots += Join-Path $env:ProgramFiles 'Unity\Hub\Editor' }
    if ($env:APPDATA) {
        $custom = Join-Path $env:APPDATA 'UnityHub\secondaryInstallPath.json'
        if (Test-Path -LiteralPath $custom) {
            $path = (Get-Content -LiteralPath $custom -Raw).Trim().Trim('"').Replace('\\', '\')
            if ($path) { $roots += $path }
        }
    }
    foreach ($root in $roots) {
        if (Test-Path -LiteralPath $root) {
            Get-ChildItem -LiteralPath $root -Directory |
                Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'Editor\Unity.exe') }
        }
    }
}

# Система
$isWindowsPc = [Environment]::OSVersion.Platform -eq 'Win32NT'
$build = [Environment]::OSVersion.Version.Build
if ($isWindowsPc -and [Environment]::Is64BitOperatingSystem -and $build -ge 19041) { Add-Result 'Windows 10/11 x64' 'OK' "Сборка $build" }
else { Add-Result 'Windows 10/11 x64' 'НЕТ' "Обнаружено: $([Environment]::OSVersion.VersionString)" }

if ($isWindowsPc) {
    $memory = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
    Add-Result 'Память' $(if ($memory -ge 16) { 'OK' } else { 'МАЛО' }) "$memory ГБ, рекомендуется от 16"
    $gpu = (Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ', '
    Add-Result 'Видеокарта' 'СВЕДЕНИЯ' $gpu
}

$drive = New-Object System.IO.DriveInfo ([System.IO.Path]::GetPathRoot($projectRoot))
$free = [math]::Floor($drive.AvailableFreeSpace / 1GB)
Add-Result 'Место на диске' $(if ($free -ge $RequiredFreeGb) { 'OK' } else { 'МАЛО' }) "$($drive.Name) свободно $free ГБ, нужно $RequiredFreeGb"

# Unity
$hub = if ($env:ProgramFiles) { Join-Path $env:ProgramFiles 'Unity Hub\Unity Hub.exe' } else { '' }
if ($hub -and (Test-Path -LiteralPath $hub)) { Add-Result 'Unity Hub' 'OK' (Get-Item -LiteralPath $hub).VersionInfo.ProductVersion }
else { Add-Result 'Unity Hub' 'НЕТ' 'https://unity.com/download' }

$versionFile = Join-Path $projectRoot 'Game\ProjectSettings\ProjectVersion.txt'
$wanted = if ((Get-Content -LiteralPath $versionFile -Raw) -match 'm_EditorVersion:\s*(\S+)') { $Matches[1] } else { 'неизвестно' }
$editors = @(Get-UnityEditors | Select-Object -ExpandProperty Name)
$branch = ($wanted -split '\.')[0..1] -join '.'
if ($editors -contains $wanted) { Add-Result 'Unity Editor' 'OK' $wanted }
elseif ($editors | Where-Object { $_.StartsWith("$branch.") }) { Add-Result 'Unity Editor' 'OK' "$($editors -join ', '). Проект создан для $wanted, Unity предложит сменить версию" }
elseif ($editors) { Add-Result 'Unity Editor' 'НЕТ' "Есть $($editors -join ', '), нужна $wanted (ветка $branch LTS)" }
else { Add-Result 'Unity Editor' 'НЕТ' "Нужна $wanted. Unity Hub > Installs > Install Editor" }

# Blender
$blender = @()
if ($env:ProgramFiles) {
    $blender = @(Get-ChildItem -Path (Join-Path $env:ProgramFiles 'Blender Foundation\*\blender.exe') -ErrorAction SilentlyContinue)
}
if ($blender) {
    $newest = $blender | Sort-Object { [version]($_.VersionInfo.ProductVersion -replace '[^\d.].*$', '') } | Select-Object -Last 1
    Add-Result 'Blender' 'OK' "$($newest.VersionInfo.ProductVersion) $($newest.FullName)"
}
else { Test-Tool 'Blender' 'blender' @('--version') '4.2' $true 'Нужен для этапа моделирования. https://www.blender.org/download/' }

# Инструменты
Test-Tool 'Git' 'git' @('--version') '2.30' $true 'https://git-scm.com/download/win'
Test-Tool 'Git LFS' 'git-lfs' @('--version') '3.0' $true 'Нужен до первого файла FBX, PSD или WAV. Входит в Git for Windows'
Test-Tool 'Python' 'python' @('--version') '3.10' $true 'Нужен для MCP Blender. https://www.python.org/downloads/'
Test-Tool 'uv' 'uv' @('--version') '0.4' $true 'Нужен для MCP Blender. https://docs.astral.sh/uv/'
Test-Tool 'Node.js' 'node' @('--version') '18.0' $false 'Нужен только для MCP на Node'
Test-Tool '.NET SDK' 'dotnet' @('--version') '8.0' $false 'Тесты логики без Unity. https://dotnet.microsoft.com/download'

$results | Format-Table -AutoSize -Wrap | Out-String -Width 200 | Write-Output
$blocking = @($results | Where-Object { $_.Статус -in 'НЕТ', 'СТАРАЯ ВЕРСИЯ', 'МАЛО' })
if ($blocking.Count -gt 0) {
    Write-Output "Требуют внимания: $($blocking.Count). План установки: Tools\SetupDependencies.ps1"
    exit 1
}
Write-Output 'Окружение готово.'
exit 0
