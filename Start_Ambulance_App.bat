@echo off
setlocal
cd /d "%~dp0"
title Emergency Ambulance Routing - One Click Launcher

echo ==============================================
echo   Emergency Ambulance Routing - Streamlit App
echo ==============================================
echo.

rem ---------- 1. Find Python ----------
set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py"
)
if not defined PY_CMD (
    echo [ERROR] Python was not found.
    echo Install Python 3.10 or newer from https://www.python.org/downloads/
    echo IMPORTANT: tick "Add python.exe to PATH" during installation.
    echo.
    pause
    exit /b 1
)

rem ---------- 2. Create private environment (first run only) ----------
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating environment, first run only...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Could not create the virtual environment.
        pause
        exit /b 1
    )
)

rem ---------- 3. Install packages (first run only) ----------
if not exist ".venv\.installed" (
    echo [2/3] Installing packages, first run only. This needs internet and takes 1-3 minutes...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>nul
    ".venv\Scripts\python.exe" -m pip install streamlit matplotlib pandas numpy
    if errorlevel 1 (
        echo.
        echo [ERROR] Package installation failed. Check your internet connection and run this file again.
        pause
        exit /b 1
    )
    echo done> ".venv\.installed"
)

rem ---------- 4. Skip Streamlit's first-run email prompt ----------
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
    if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
    (
        echo [general]
        echo email = ""
    ) > "%USERPROFILE%\.streamlit\credentials.toml"
)

rem ---------- 5. Launch ----------
echo [3/3] Starting the app. Your browser will open automatically.
echo If it does not, open:  http://localhost:8501
echo Keep this window open while using the app. Close it or press Ctrl+C to stop.
echo.

".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo [ERROR] The app stopped with an error. See the message above.
    pause
)
endlocal
