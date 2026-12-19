@echo off
:: Starts Quota-Tray from source. Installs the dependencies on first run.
:: Options are passed on: run.bat --demo, run.bat --test-sound reset, run.bat --lang=fr
cd /d "%~dp0"
py -3 -c "import pystray, PIL" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    py -3 -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Could not install the dependencies.
        pause
        exit /b 1
    )
)
start "" pyw -3 run.pyw %*
