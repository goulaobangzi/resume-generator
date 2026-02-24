@echo off
chcp 65001 >nul
title Resume Generator

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python and add to PATH.
    pause
    exit /b 1
)

if not "%~1"=="" (
    set "JSON_FILE=%~1"
    goto :generate
)

echo Selecting JSON file...
set "JSON_FILE="
for /f "usebackq delims=" %%i in (`powershell -noprofile -command "Add-Type -AssemblyName System.Windows.Forms; $f = New-Object System.Windows.Forms.OpenFileDialog; $f.Filter = 'JSON files (*.json)|*.json|All files (*.*)|*.*'; $f.Title = 'Select resume JSON'; $f.InitialDirectory = '%~dp0'; if ($f.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { $f.FileName }"`) do set "JSON_FILE=%%i"

if not defined JSON_FILE (
    echo No file selected.
    pause
    exit /b 0
)

:generate
echo.
echo Closing PDF viewers...
taskkill /f /im Acrobat.exe >nul 2>&1
taskkill /f /im AcroRd32.exe >nul 2>&1
taskkill /f /im FoxitPDFReader.exe >nul 2>&1
taskkill /f /im foxitreader.exe >nul 2>&1
timeout /t 1 /nobreak >nul

echo Generating resume...
echo Input:  %JSON_FILE%
echo Output: %~dp0
echo.

python "%~dp0generate_resume_html.py" "%JSON_FILE%" "%~dp0"
set EXITCODE=%errorlevel%

if %EXITCODE% == 0 (
    echo.
    echo SUCCESS - PDF saved to current folder.
    explorer "%~dp0"
) else (
    echo.
    echo FAILED - error code %EXITCODE%
    echo Please check the error message above.
)

echo.
pause