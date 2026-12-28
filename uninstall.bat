@echo off
title Uninstall OmniScreen Cleanup
cd /d "%~dp0"

echo ======================================================================
echo                 OMNISCREEN CLEAN UNINSTALL HELPER
echo ======================================================================
echo.

echo [1/4] Stopping any running OmniScreen instances...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8765" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)
taskkill /F /IM OmniScreen.exe >nul 2>&1

echo [2/4] Removing Windows startup entry...
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "OmniScreen" /f >nul 2>&1

echo [3/4] Removing OmniScreen Windows Firewall rules (if present)...
netsh advfirewall firewall delete rule name="OmniScreen Reality Hub" >nul 2>&1
netsh advfirewall firewall delete rule name="OmniScreen UDP Discovery" >nul 2>&1

echo [4/4] Checking local database and logs at "%LOCALAPPDATA%\OmniScreen"...
if exist "%LOCALAPPDATA%\OmniScreen" (
    choice /C YN /N /M "Delete saved local screen history & logs in %LOCALAPPDATA%\OmniScreen? [Y/N]: "
    if errorlevel 2 (
        echo Kept local data at "%LOCALAPPDATA%\OmniScreen".
    ) else (
        rmdir /s /q "%LOCALAPPDATA%\OmniScreen" >nul 2>&1
        echo Deleted local data at "%LOCALAPPDATA%\OmniScreen".
    )
) else (
    echo No local data folder found.
)

echo.
echo Cleanup complete. If using a Scoop install, run: scoop uninstall omniscreen --purge
echo If using the portable ZIP, you can now safely delete this extracted OmniScreen folder.
pause
