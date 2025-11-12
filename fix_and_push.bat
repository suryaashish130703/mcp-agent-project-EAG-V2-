@echo off
echo ========================================
echo Fix Remote and Push to GitHub
echo ========================================
echo.

REM Remove incorrect remotes
echo Step 1: Removing incorrect remotes...
git remote remove origin 2>nul
git remote remove orign 2>nul

echo.
echo ========================================
echo IMPORTANT: Create GitHub Repository First!
echo ========================================
echo.
echo Before continuing, you MUST:
echo 1. Go to https://github.com/new
echo 2. Repository name: mcp_gmail (or any name you want)
echo 3. Choose Public or Private
echo 4. DO NOT initialize with README
echo 5. Click "Create repository"
echo.
pause

echo.
set /p REPO_NAME="Enter your GitHub repository name (e.g., mcp_gmail): "

if "%REPO_NAME%"=="" (
    echo ERROR: Repository name cannot be empty!
    pause
    exit /b 1
)

set REPO_URL=https://github.com/suryaashish130703/%REPO_NAME%.git

echo.
echo Step 2: Adding correct remote...
git remote add origin %REPO_URL%

echo.
echo Step 3: Verifying remote...
git remote -v

echo.
echo Step 4: Pushing to GitHub...
echo NOTE: You will be asked to authenticate
echo       Use your Personal Access Token (not password)
echo.
git push -u origin main

if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Push failed!
    echo ========================================
    echo.
    echo Possible issues:
    echo 1. Repository doesn't exist - Create it on GitHub first!
    echo 2. Authentication failed - Use Personal Access Token
    echo 3. Wrong repository name - Check the name on GitHub
    echo.
) else (
    echo.
    echo ========================================
    echo SUCCESS! Code uploaded to GitHub!
    echo ========================================
    echo.
    echo Your MCP SSE Server file link:
    echo https://github.com/suryaashish130703/%REPO_NAME%/blob/main/mcp_server_telegram_sse_server.py
    echo.
)

pause

