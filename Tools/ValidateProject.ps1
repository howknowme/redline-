<#
.SYNOPSIS
  Проверяет файлы проекта, логику через .NET и, по запросу, проект в Unity.
.DESCRIPTION
  -RunUnity запускает Unity Editor без окна: REDLINE > Validate Project и тесты EditMode и PlayMode.
  Перед этим закройте проект в Unity и один раз выполните REDLINE > Setup Project.
.EXAMPLE
  powershell -ExecutionPolicy RemoteSigned -File Tools\ValidateProject.ps1
  powershell -ExecutionPolicy RemoteSigned -File Tools\ValidateProject.ps1 -RunUnity
#>
[CmdletBinding()]
param(
    [switch]$RunUnity,
    [string]$UnityPath
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$game = Join-Path $projectRoot 'Game'
$script:failed = 0

function Write-Result([string]$Status, [string]$Name, [string]$Detail = '') {
    if ($Status -eq 'FAIL') { $script:failed++ }
    Write-Output ('{0,-11} {1} {2}' -f $Status, $Name, $Detail).TrimEnd()
}

# Файлы
$required = 'CLAUDE.md', 'References/REDLINE.png', 'References/DESIGN.md', 'Documentation/NEXT_TASK.md',
    'Game/Packages/manifest.json', 'Game/ProjectSettings/ProjectVersion.txt',
    'Game/Assets/REDLINE/Editor/RedlineProjectBootstrap.cs',
    'Game/Assets/REDLINE/Localization/Tables/ru.json', 'Game/Assets/REDLINE/Localization/Tables/en.json'
$missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $projectRoot $_)) })
if ($missing.Count -eq 0) { Write-Result 'PASS' 'Структура проекта' }
else { Write-Result 'FAIL' 'Структура проекта' ($missing -join ', ') }

$badJson = @()
Get-ChildItem -LiteralPath (Join-Path $game 'Assets/REDLINE') -Recurse -File |
    Where-Object { $_.Extension -in '.json', '.asmdef' } | ForEach-Object {
        try { Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null }
        catch { $badJson += $_.Name }
    }
if ($badJson.Count -eq 0) { Write-Result 'PASS' 'JSON и asmdef' }
else { Write-Result 'FAIL' 'JSON и asmdef' ($badJson -join ', ') }

# Логика
if (Get-Command dotnet -ErrorAction SilentlyContinue) {
    & dotnet test (Join-Path $projectRoot 'Tools/DotNet/Redline.sln') --nologo --verbosity quiet | Out-Host
    Write-Result $(if ($LASTEXITCODE -eq 0) { 'PASS' } else { 'FAIL' }) 'Тесты логики (.NET)'
}
else { Write-Result 'NOT TESTED' 'Тесты логики (.NET)' 'нет .NET SDK 8' }

# Unity
if (-not $RunUnity) {
    Write-Result 'NOT TESTED' 'Проект в Unity' 'добавьте -RunUnity'
}
else {
    if (-not $UnityPath) {
        $wanted = if ((Get-Content -LiteralPath (Join-Path $game 'ProjectSettings/ProjectVersion.txt') -Raw) -match 'm_EditorVersion:\s*(\S+)') { $Matches[1] }
        $UnityPath = Join-Path "$env:ProgramFiles" "Unity\Hub\Editor\$wanted\Editor\Unity.exe"
    }

    if (-not (Test-Path -LiteralPath $UnityPath)) { Write-Result 'BLOCKED' 'Проект в Unity' "не найден $UnityPath, укажите -UnityPath" }
    elseif (Test-Path -LiteralPath (Join-Path $game 'Temp/UnityLockfile')) { Write-Result 'BLOCKED' 'Проект в Unity' 'закройте проект в Unity' }
    else {
        $logs = Join-Path $game 'Logs'
        New-Item -ItemType Directory -Path $logs -Force | Out-Null
        $runs = @(
            @{ Name = 'Validate Project'; Arguments = '-quit -executeMethod Redline.Editor.RedlineProjectValidator.ValidateBatch' }
            @{ Name = 'Тесты EditMode'; Arguments = "-runTests -testPlatform EditMode -testResults `"$logs\EditMode.xml`"" }
            @{ Name = 'Тесты PlayMode'; Arguments = "-runTests -testPlatform PlayMode -testResults `"$logs\PlayMode.xml`"" }
        )
        foreach ($run in $runs) {
            $log = Join-Path $logs (($run.Name -replace '\W', '_') + '.log')
            $process = Start-Process -FilePath $UnityPath -Wait -PassThru -ArgumentList "-batchmode -projectPath `"$game`" -logFile `"$log`" $($run.Arguments)"
            Write-Result $(if ($process.ExitCode -eq 0) { 'PASS' } else { 'FAIL' }) $run.Name "журнал $log"
        }
    }
}

exit $(if ($script:failed -gt 0) { 1 } else { 0 })
