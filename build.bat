@echo off
chcp 65001 >nul
setlocal
:: Builds dist\QuotaTray\QuotaTray.exe and dist\QuotaTray.zip with PyInstaller.
::   build.bat       build, then wait for a key
::   build.bat ci    build without pausing (GitHub Actions)
:: Needs Python 3 for Windows (the "py" launcher). Build tools are installed with pip.

cd /d "%~dp0"
py -3 -m pip install --quiet --disable-pip-version-check -r requirements-build.txt
if errorlevel 1 (
    echo Could not install the build tools.
    set "ERR=1"
    goto :end
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
py -3 -m PyInstaller --noconfirm --clean --windowed --name QuotaTray ^
    --icon assets\quota-tray.ico --distpath dist --workpath build ^
    --hidden-import pystray._win32 --hidden-import PIL._tkinter_finder ^
    --add-data "quota_tray\assets;quota_tray\assets" ^
    run.pyw
set "ERR=%errorlevel%"
if exist QuotaTray.spec del QuotaTray.spec
if not "%ERR%"=="0" goto :end

for %%F in (LICENSE README.md README.fr.md THIRD_PARTY_NOTICES.md SECURITY.md CHANGELOG.md CONTRIBUTING.md) do (
    copy /y %%F dist\QuotaTray\ >nul
    if errorlevel 1 (
        echo Could not copy %%F.
        set "ERR=1"
        goto :end
    )
)
powershell -NoProfile -Command "Compress-Archive -Path dist\QuotaTray -DestinationPath dist\QuotaTray.zip -Force"
set "ERR=%errorlevel%"

:end
echo.
if "%ERR%"=="0" (echo Built: dist\QuotaTray\QuotaTray.exe and dist\QuotaTray.zip) else (echo Build failed, see the errors above.)
if /i not "%~1"=="ci" pause
exit /b %ERR%
