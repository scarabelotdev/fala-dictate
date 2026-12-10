<#
.SYNOPSIS
    Installs or removes a silent Windows Startup shortcut for fala-dictate.

.DESCRIPTION
    Creates a Startup shortcut (.lnk) in the current user's Windows Startup folder
    that launches fala.py silently using pythonw.exe (no console window flash on login).
    Pass -Uninstall to remove the shortcut.

.EXAMPLE
    .\install_autostart.ps1
    .\install_autostart.ps1 -Uninstall
#>

[CmdletBinding()]
param(
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"

$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "fala-dictate.lnk"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FalaScript = Join-Path $ScriptDir "fala.py"

if ($Uninstall) {
    if (Test-Path $ShortcutPath) {
        Remove-Item -Path $ShortcutPath -Force
        Write-Host "Removed autostart shortcut: $ShortcutPath" -ForegroundColor Yellow
    } else {
        Write-Host "Autostart shortcut is not installed." -ForegroundColor Gray
    }
    exit 0
}

if (-not (Test-Path $FalaScript)) {
    Write-Error "Could not find fala.py at $FalaScript"
    exit 1
}

# Prefer local .venv pythonw.exe, then system pythonw.exe, then python.exe
$VenvPythonW = Join-Path $ScriptDir ".venv\Scripts\pythonw.exe"
$VenvPython = Join-Path $ScriptDir ".venv\Scripts\python.exe"

if (Test-Path $VenvPythonW) {
    $PythonExe = $VenvPythonW
} elseif (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
} else {
    $Cmd = Get-Command pythonw.exe -ErrorAction SilentlyContinue
    if (-not $Cmd) {
        $Cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    }
    if (-not $Cmd) {
        Write-Error "Python was not found in .venv or PATH. Install Python 3.10+ first."
        exit 1
    }
    $PythonExe = $Cmd.Source
}

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $PythonExe
$Shortcut.Arguments = "`"$FalaScript`" _daemon"
$Shortcut.WorkingDirectory = $ScriptDir
$Shortcut.WindowStyle = 7  # Minimized / hidden
$Shortcut.Description = "fala-dictate global voice dictation daemon"
$Shortcut.Save()

Write-Host "Installed Windows Startup shortcut:" -ForegroundColor Green
Write-Host "  Shortcut : $ShortcutPath"
Write-Host "  Target   : $PythonExe `"$FalaScript`" _daemon"
Write-Host ""
Write-Host "fala-dictate will now start silently every time you sign in to Windows."
