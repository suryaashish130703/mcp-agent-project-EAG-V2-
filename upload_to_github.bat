@echo off
echo ========================================
echo Upload to GitHub - MCP Agent Project
echo ========================================
echo.

REM Check if git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed!
    echo Please install Git from: https://git-scm.com/download/win
    pause
    exit /b 1
)

echo Step 1: Initializing git repository...
git init

echo.
echo Step 2: Adding all files...
git add .

echo.
echo Step 3: Creating initial commit...
git commit -m "Initial commit: MCP Agent with SSE Server"

echo.
echo Step 4: Setting branch to main...
git branch -M main

echo.
echo ========================================
echo IMPORTANT: You need to provide your GitHub repository URL
echo ========================================
echo.
echo Format: https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
echo Example: https://github.com/johndoe/mcp-agent-project.git
echo.
set /p REPO_URL="Enter your GitHub repository URL: "

if "%REPO_URL%"=="" (
    echo ERROR: Repository URL cannot be empty!
    pause
    exit /b 1
)

echo.
echo Step 5: Adding remote repository...
git remote add origin %REPO_URL%

echo.
echo Step 6: Pushing to GitHub...
echo NOTE: You will be asked to authenticate with GitHub
echo       Use your Personal Access Token (not password)
echo.
git push -u origin main

if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Push failed!
    echo ========================================
    echo.
    echo Common issues:
    echo 1. Authentication failed - Use Personal Access Token
    echo 2. Repository not found - Check the URL
    echo 3. Remote already exists - Run: git remote remove origin
    echo.
    echo To get a Personal Access Token:
    echo 1. Go to GitHub -^> Settings -^> Developer settings
    echo 2. Personal access tokens -^> Tokens (classic)
    echo 3. Generate new token -^> Select "repo" scope
    echo.
) else (
    echo.
    echo ========================================
    echo SUCCESS! Code uploaded to GitHub!
    echo ========================================
    echo.
    echo Your MCP SSE Server file link:
    echo %REPO_URL:~0,-4%/blob/main/mcp_server_telegram_sse_server.py
    echo.
    echo Share this link with your trainer!
    echo.
)

pause

