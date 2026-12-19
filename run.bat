@echo off
cd /d "%~dp0"
title Emergency Ambulance Routing - Streamlit Demo

where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py"
    ) else (
        echo Python was not found in PATH. Please install Python 3.10+ and try again.
        pause
        exit /b 1
    )
)

rem Skip Streamlit's first-run Email prompt if credentials.toml does not exist yet
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
    if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
    (
        echo [general]
        echo email = ""
    ) > "%USERPROFILE%\.streamlit\credentials.toml"
)

echo Starting Emergency Ambulance Routing demo...
echo Your browser will open automatically (usually http://localhost:8501).
echo Keep this window open while presenting. Press Ctrl+C to stop.
echo.

%PY_CMD% -m streamlit run app.py
if %errorlevel% neq 0 (
    echo.
    echo Failed to start Streamlit. Checking installed packages...
    %PY_CMD% -c "import streamlit, matplotlib"
    echo.
    echo If a package is missing, run:  %PY_CMD% -m pip install -r requirements.txt
    pause
)
