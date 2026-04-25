@echo off
cd /d "%~dp0"
echo.
echo ========================================
echo   52주 트렌드 분석 대시보드
echo   분산투자는 시간이 해결해주지 않는다
echo ========================================
echo.
set "DASHBOARD_FILE=trend_dashboard.py"

if not exist "%DASHBOARD_FILE%" (
    echo ERROR: trend_dashboard.py 파일을 찾을 수 없습니다.
    echo 이 파일과 같은 폴더에 있는지 확인해 주세요.
    pause
    exit /b 1
)

set "PY_CMD=py"
where py > nul 2>&1
if %errorlevel% neq 0 (
    where python > nul 2>&1
    if %errorlevel% neq 0 (
        echo ERROR: Python이 설치되어 있지 않습니다.
        echo https://www.python.org/downloads/ 에서 설치해 주세요.
        pause
        exit /b 1
    )
    set "PY_CMD=python"
)

%PY_CMD% -m pip show streamlit > nul 2>&1
if %errorlevel% neq 0 (
    echo 필요한 패키지를 설치합니다...
    %PY_CMD% -m pip install streamlit plotly pandas openpyxl
    echo.
)

echo 브라우저가 자동으로 열립니다!
echo 종료하려면 이 창에서 Ctrl+C 를 누르세요.
echo.
%PY_CMD% -m streamlit run "%DASHBOARD_FILE%"
pause
