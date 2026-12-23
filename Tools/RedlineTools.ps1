<#
.SYNOPSIS
  Общие функции скриптов REDLINE. Подключается через dot-sourcing, сам ничего не делает.
#>

function Get-ProjectUnityVersion([string]$ProjectRoot) {
    $file = Join-Path $ProjectRoot 'Game/ProjectSettings/ProjectVersion.txt'
    if ((Test-Path -LiteralPath $file) -and (Get-Content -LiteralPath $file -Raw) -match 'm_EditorVersion:\s*(\S+)') { return $Matches[1] }
    return 'неизвестно'
}

# Папки установленных редакторов; имя папки равно версии.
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

# Unity.exe версии проекта. Другая версия не подставляется: Unity переделала бы файлы проекта.
function Find-ProjectUnity([string]$ProjectRoot) {
    $wanted = Get-ProjectUnityVersion $ProjectRoot
    $editor = Get-UnityEditors | Where-Object { $_.Name -eq $wanted } | Select-Object -First 1
    if ($editor) { return Join-Path $editor.FullName 'Editor\Unity.exe' }
    return $null
}
