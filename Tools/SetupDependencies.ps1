<#
.SYNOPSIS
  Устанавливает недостающие программы из официального каталога winget.
.DESCRIPTION
  Без параметров только показывает план. С -Install спрашивает подтверждение перед каждой программой.
  Не меняет ExecutionPolicy, UAC, Defender и другие защиты. Если установщику нужны права администратора,
  Windows покажет обычный запрос.
.EXAMPLE
  powershell -ExecutionPolicy RemoteSigned -File Tools\SetupDependencies.ps1
  powershell -ExecutionPolicy RemoteSigned -File Tools\SetupDependencies.ps1 -Install
#>
[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$IncludeOptional
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot

$packages = @(
    [pscustomobject]@{ Name = 'Unity Hub'; Id = 'Unity.UnityHub'; Optional = $false; Purpose = 'Установка Unity Editor' }
    [pscustomobject]@{ Name = 'Blender'; Id = 'BlenderFoundation.Blender'; Optional = $false; Purpose = 'Модели автомобиля' }
    [pscustomobject]@{ Name = 'Git'; Id = 'Git.Git'; Optional = $false; Purpose = 'Репозиторий и Git LFS' }
    [pscustomobject]@{ Name = 'Python 3.12'; Id = 'Python.Python.3.12'; Optional = $false; Purpose = 'MCP Blender' }
    [pscustomobject]@{ Name = 'uv'; Id = 'astral-sh.uv'; Optional = $false; Purpose = 'MCP Blender' }
    [pscustomobject]@{ Name = '.NET SDK 8'; Id = 'Microsoft.DotNet.SDK.8'; Optional = $true; Purpose = 'Тесты логики без Unity' }
    [pscustomobject]@{ Name = 'Node.js LTS'; Id = 'OpenJS.NodeJS.LTS'; Optional = $true; Purpose = 'MCP на Node, если понадобится' }
)

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Output 'winget не найден. Установите "Установщик приложений" из Microsoft Store или скачайте программы вручную:'
    Write-Output '  Unity Hub  https://unity.com/download'
    Write-Output '  Blender    https://www.blender.org/download/'
    Write-Output '  Git        https://git-scm.com/download/win'
    Write-Output '  Python     https://www.python.org/downloads/'
    Write-Output '  uv         https://docs.astral.sh/uv/'
    exit 1
}

$failed = 0
foreach ($package in $packages) {
    if ($package.Optional -and -not $IncludeOptional) {
        Write-Output "ПРОПУСК  $($package.Name): необязательно ($($package.Purpose)), добавьте -IncludeOptional"
        continue
    }

    & winget list --id $package.Id --exact --source winget --accept-source-agreements | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Output "ЕСТЬ     $($package.Name)"
        continue
    }

    if (-not $Install) {
        Write-Output "ПЛАН     $($package.Name): winget install --id $($package.Id) ($($package.Purpose))"
        continue
    }

    $answer = Read-Host "Установить $($package.Name) ($($package.Purpose))? [y/N]"
    if ($answer -notmatch '^(y|yes|д|да)$') {
        Write-Output "ОТКАЗ    $($package.Name)"
        continue
    }

    & winget install --id $package.Id --exact --source winget --accept-source-agreements
    if ($LASTEXITCODE -eq 0) { Write-Output "ГОТОВО   $($package.Name)" }
    else {
        $failed++
        Write-Output "ОШИБКА   $($package.Name): код $LASTEXITCODE"
    }
}

$versionFile = Join-Path $projectRoot 'Game\ProjectSettings\ProjectVersion.txt'
$wanted = if ((Get-Content -LiteralPath $versionFile -Raw) -match 'm_EditorVersion:\s*(\S+)') { $Matches[1] } else { 'Unity 6.3 LTS' }
Write-Output ''
Write-Output "Unity Editor ставится вручную, потому что требует входа и лицензии:"
Write-Output "  Unity Hub > Installs > Install Editor > $wanted или новее в той же ветке LTS"
Write-Output '  Модуль: Windows Build Support (IL2CPP). Мобильные платформы и WebGL не нужны.'
if (-not $Install) { Write-Output 'Ничего не установлено. Для установки запустите скрипт с -Install.' }
exit $(if ($failed -gt 0) { 1 } else { 0 })
