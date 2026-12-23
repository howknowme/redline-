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

# Unity.exe версии проекта, а если её нет - самая новая правка той же ветки LTS не старее версии проекта.
# Другая ветка не подставляется: Unity переделала бы файлы проекта.
function Find-ProjectUnity([string]$ProjectRoot) {
    $wanted = Get-ProjectUnityVersion $ProjectRoot
    if ($wanted -notmatch '^(\d+\.\d+)\.(\d+)f\d+$') { return $null }
    $branch = $Matches[1]
    $patch = [int]$Matches[2]
    $editor = Get-UnityEditors |
        Where-Object { $_.Name -match "^$([regex]::Escape($branch))\.(\d+)f\d+$" -and [int]$Matches[1] -ge $patch } |
        Sort-Object @{ Expression = { $_.Name -eq $wanted }; Descending = $true },
                    @{ Expression = { [int]($_.Name -replace '^\d+\.\d+\.(\d+)f\d+$', '$1') }; Descending = $true } |
        Select-Object -First 1
    if ($editor) { return Join-Path $editor.FullName 'Editor/Unity.exe' }
    return $null
}

# Unity Hub можно поставить в любую папку, поэтому кроме обычного пути проверяется список программ Windows.
function Find-UnityHub {
    if ($env:ProgramFiles) {
        $usual = Join-Path $env:ProgramFiles 'Unity Hub/Unity Hub.exe'
        if (Test-Path -LiteralPath $usual) { return $usual }
    }
    $keys = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
    $entry = Get-ItemProperty -Path $keys -ErrorAction SilentlyContinue |
        Where-Object { $_.PSObject.Properties['DisplayName'] -and $_.DisplayName -like 'Unity Hub*' } | Select-Object -First 1
    if ($entry) { return $entry.DisplayName }
    return $null
}

# Имена серверов MCP из файла настроек. ConvertFrom-Json в Windows PowerShell 5.1 не читает .claude.json,
# если в нём есть ключи, отличающиеся только регистром (пути C:/ и c:/).
function Get-McpServerNames([string]$File, [string]$ProjectRoot) {
    $raw = Get-Content -LiteralPath $File -Raw -Encoding UTF8
    if ($PSVersionTable.PSVersion.Major -ge 6) { $config = ConvertFrom-Json -InputObject $raw -AsHashtable }
    else {
        Add-Type -AssemblyName System.Web.Extensions
        $reader = New-Object System.Web.Script.Serialization.JavaScriptSerializer
        $reader.MaxJsonLength = [int]::MaxValue
        $reader.RecursionLimit = 1000
        $config = $reader.DeserializeObject($raw)
    }
    if ($config['mcpServers']) { $config['mcpServers'].Keys }
    if ($config['projects']) {
        $root = $ProjectRoot.Replace('\', '/').TrimEnd('/')
        foreach ($path in @($config['projects'].Keys)) {
            if ($path.Replace('\', '/').TrimEnd('/') -eq $root -and $config['projects'][$path]['mcpServers']) {
                $config['projects'][$path]['mcpServers'].Keys
            }
        }
    }
}
