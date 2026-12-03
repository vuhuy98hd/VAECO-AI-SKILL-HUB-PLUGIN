@echo off
chcp 65001 >nul
echo =======================================================
echo   AMOS APN 8 Log Analyzer - VAECO MRO Data Tool
echo =======================================================

if "%~1"=="" (
    echo [HUONG DAN] Keo tha file log APN 8 (.xlsx / .xls / .csv) vao file .bat nay.
    echo Hoac go lenh: run_analyzer.bat ^<duong_dan_file_log^>
    echo.
    set /p input_file="Nhap duong dan file log APN 8: "
) else (
    set "input_file=%~1"
)

if not exist "%input_file%" (
    echo [LOI] Khong tim thay file: "%input_file%"
    pause
    exit /b 1
)

python "%~dp0apn8_analyzer.py" -i "%input_file%" -o "%~dp0..\output"
pause
