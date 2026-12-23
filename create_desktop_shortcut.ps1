# Create Desktop Shortcuts for Smart ASL Learning Platform
$WshShell = New-Object -ComObject WScript.Shell
$ProjectDir = "D:\New folder (2)"
$TargetBat = Join-Path $ProjectDir "launch.bat"

$DesktopPaths = @(
    [Environment]::GetFolderPath('Desktop'),
    "C:\Users\black\Desktop"
) | Select-Object -Unique

foreach ($Desktop in $DesktopPaths) {
    if (Test-Path $Desktop) {
        # 1. Main Launcher Shortcut (.lnk) - Starts server & opens browser
        $ShortcutPath = Join-Path $Desktop "Smart ASL Platform.lnk"
        $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
        $Shortcut.TargetPath = $TargetBat
        $Shortcut.WorkingDirectory = $ProjectDir
        $Shortcut.Description = "Launch Smart ASL Learning Platform"
        $Shortcut.IconLocation = "shell32.dll,14"
        $Shortcut.Save()
        Write-Host "Created shortcut: $ShortcutPath"

        # 2. Direct Web Bookmark (.url)
        $UrlPath = Join-Path $Desktop "Smart ASL Website.url"
        "[InternetShortcut]`nURL=http://localhost:8000`nIconIndex=14`nIconFile=shell32.dll" | Out-File -FilePath $UrlPath -Encoding ascii
        Write-Host "Created web link: $UrlPath"
    }
}
