<#
.SYNOPSIS
  Проверяет ПК и проект REDLINE, пишет отчёт и открывает проект в Unity.
.DESCRIPTION
  Ничего не устанавливает и не меняет настройки. Отчёт: Game\Logs\START_REDLINE.txt.
  План установки недостающих программ показывает Tools\SetupDependencies.ps1.
.PARAMETER NoOpen
  Только проверка, Unity не открывать.
.PARAMETER RunUnityTests
  Дополнительно проверить проект и тесты EditMode и PlayMode в Unity. Сначала один раз нужен REDLINE > Setup Project.
.EXAMPLE
  powershell -ExecutionPolicy RemoteSigned -File START_REDLINE.ps1
  powershell -ExecutionPolicy RemoteSigned -File START_REDLINE.ps1 -NoOpen
#>
[CmdletBinding()]
param(
    [switch]$NoOpen,
    [switch]$RunUnityTests
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$tools = Join-Path $projectRoot 'Tools'
$game = Join-Path $projectRoot 'Game'
$report = New-Object System.Collections.Generic.List[string]
$problems = New-Object System.Collections.Generic.List[string]

function Write-Line([string]$Text = '') {
    Write-Host $Text
    $report.Add($Text)
}

function Write-Section([string]$Title) {
    Write-Line
    Write-Line "== $Title =="
}

# Ошибка одной проверки не отменяет остальные.
function Invoke-Check([string]$Title, [string]$Script, [hashtable]$Parameters = @{}) {
    Write-Section $Title
    try {
        $global:LASTEXITCODE = 0
        & (Join-Path $tools $Script) @Parameters | ForEach-Object { Write-Line ([string]$_).TrimEnd() }
        if ($LASTEXITCODE -ne 0) { $problems.Add("$Title : есть замечания, см. раздел отчёта") }
    }
    catch {
        Write-Line "Ошибка: $($_.Exception.Message)"
        $problems.Add("$Title : $($_.Exception.Message)")
    }
}

# Только имена серверов: в настройках MCP могут лежать ключи, поэтому содержимое не выводится.
function Get-McpServerNames {
    $files = @((Join-Path $projectRoot '.mcp.json'), (Join-Path $HOME '.claude.json'))
    if ($env:APPDATA) { $files += Join-Path $env:APPDATA 'Claude\claude_desktop_config.json' }
    foreach ($file in $files) {
        if (-not (Test-Path -LiteralPath $file)) { continue }
        try {
            $config = Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($config.PSObject.Properties['mcpServers']) { $config.mcpServers.PSObject.Properties.Name }
        }
        catch { Write-Line "Не удалось прочитать $(Split-Path -Leaf $file)" }
    }
}

Write-Line "REDLINE - DRIFT CULTURE. $(Get-Date -Format 'yyyy-MM-dd HH:mm')"

Invoke-Check 'Программы' 'CheckEnvironment.ps1'

Write-Section 'MCP'
$servers = @(Get-McpServerNames | Sort-Object -Unique)
foreach ($name in 'Unity', 'Blender') {
    $found = @($servers | Where-Object { $_ -like "*$name*" })
    if ($found.Count -gt 0) { Write-Line "$name MCP: есть в настройках ($($found -join ', ')). Соединение не проверялось." }
    else { Write-Line "$name MCP: не настроен. Нужен только для этапов в Unity и Blender." }
}

$parameters = @{}
if ($RunUnityTests) { $parameters.RunUnity = $true }
Invoke-Check 'Проект и тесты' 'ValidateProject.ps1' $parameters

Write-Section 'Unity'
. (Join-Path $tools 'RedlineTools.ps1')
$unity = Find-ProjectUnity $projectRoot
$wanted = Get-ProjectUnityVersion $projectRoot
if (-not $unity) {
    Write-Line "Unity $wanted не найдена. Установите её через Unity Hub > Installs."
    $problems.Add("Unity $wanted не найдена")
}
elseif ($NoOpen) { Write-Line "Найдена: $unity" }
elseif (Test-Path -LiteralPath (Join-Path $game 'Temp/UnityLockfile')) { Write-Line 'Проект уже открыт в Unity.' }
else {
    try {
        Start-Process -FilePath $unity -ArgumentList "-projectPath `"$game`""
        Write-Line "Открывается: $unity"
        if (-not (Test-Path -LiteralPath (Join-Path $game 'Assets/REDLINE/Scenes/REDLINE_Main.unity'))) {
            Write-Line 'Первый запуск: дождитесь импорта и выполните REDLINE > Setup Project.'
        }
    }
    catch {
        Write-Line "Unity не запустилась: $($_.Exception.Message)"
        $problems.Add("Unity не запустилась: $($_.Exception.Message)")
    }
}

Write-Section 'Итог'
if ($problems.Count -eq 0) { Write-Line 'Ошибок нет.' }
else { foreach ($problem in $problems) { Write-Line "- $problem" } }

$logs = Join-Path $game 'Logs'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
$reportFile = Join-Path $logs 'START_REDLINE.txt'
# Имя пользователя из путей в отчёт не попадает: его удобно пересылать.
$text = ($report -join [Environment]::NewLine).Replace($HOME, '~')
[System.IO.File]::WriteAllText($reportFile, $text, (New-Object System.Text.UTF8Encoding $true))
Write-Host "Отчёт: $reportFile"
exit $(if ($problems.Count -gt 0) { 1 } else { 0 })
