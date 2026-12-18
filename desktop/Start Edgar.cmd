@echo off
rem Starts Edgar's desktop window. The first run creates desktop\.venv and installs what it needs.
setlocal
set "HERE=%~dp0"
set "VENV=%HERE%.venv"
if not defined EDGAR_AGENT_SDK set "EDGAR_AGENT_SDK=%HERE%..\..\Open-ERP-Agent-SDK\python"
rem Open ERP's shared library supplies its light/dark colors and saved View > Dark Mode setting; only that code is used, so skip its dependencies.
if not defined EDGAR_OPEN_ERP_COMMON set "EDGAR_OPEN_ERP_COMMON=%HERE%..\..\Open-ERP-DEV\libs\qms_common"
if not exist "%VENV%\Scripts\pythonw.exe" (
    echo Setting up Edgar's desktop window for the first time. This takes a minute...
    py -3.13 -m venv "%VENV%" || py -3 -m venv "%VENV%" || goto :fail
    "%VENV%\Scripts\python.exe" -m pip install -q -r "%HERE%requirements.txt" || goto :fail
    "%VENV%\Scripts\python.exe" -m pip install -q -e "%EDGAR_AGENT_SDK%" || goto :fail
)
rem Windows set up before Edgar moved to Qt need PySide6 added.
"%VENV%\Scripts\python.exe" -c "import PySide6" 2>nul || "%VENV%\Scripts\python.exe" -m pip install -q -r "%HERE%requirements.txt" || goto :fail
if exist "%EDGAR_OPEN_ERP_COMMON%\pyproject.toml" (
    "%VENV%\Scripts\python.exe" -c "import qms_common.theme" 2>nul || "%VENV%\Scripts\python.exe" -m pip install -q --no-deps -e "%EDGAR_OPEN_ERP_COMMON%"
)
cd /d "%HERE%"
start "" "%VENV%\Scripts\pythonw.exe" -m edgar_desktop
exit /b 0

:fail
echo Setup failed; see the messages above. Edgar needs Python 3.11 or newer and the Open ERP Agent SDK.
rmdir /s /q "%VENV%" 2>nul
pause
exit /b 1
