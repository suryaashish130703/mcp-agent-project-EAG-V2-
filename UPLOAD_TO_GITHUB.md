# 📤 How to Upload Code to GitHub

## Step-by-Step Guide

### Step 1: Create a GitHub Repository

1. Go to [GitHub.com](https://github.com) and sign in
2. Click the **"+"** icon in the top right corner
3. Select **"New repository"**
4. Fill in:
   - **Repository name:** `mcp-agent-project` (or any name you prefer)
   - **Description:** "MCP Agent with Telegram, Gmail, and Google Drive integration"
   - **Visibility:** Choose **Public** (or Private if you prefer)
   - **DO NOT** check "Initialize with README" (we already have one)
5. Click **"Create repository"**

### Step 2: Copy Your Repository URL

After creating the repository, GitHub will show you a URL like:
```
https://github.com/YOUR_USERNAME/mcp-agent-project.git
```

**Copy this URL** - you'll need it in Step 5.

### Step 3: Open Terminal/Command Prompt

**Windows:**
- Press `Win + R`
- Type `cmd` and press Enter
- Or search for "Command Prompt" in Start menu

**Or use PowerShell:**
- Press `Win + X`
- Select "Windows PowerShell" or "Terminal"

### Step 4: Navigate to Your Project Folder

```cmd
cd "C:\Users\surya\OneDrive\Desktop\week-8\S8 Share"
```

### Step 5: Initialize Git and Push to GitHub

Run these commands **one by one**:

```cmd
REM Initialize git repository
git init

REM Add all files (respects .gitignore)
git add .

REM Create first commit
git commit -m "Initial commit: MCP Agent with SSE Server"

REM Rename branch to main (if needed)
git branch -M main

REM Add your GitHub repository as remote
REM REPLACE YOUR_USERNAME and YOUR_REPO_NAME with your actual values
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

REM Push to GitHub
git push -u origin main
```

### Step 6: Authenticate with GitHub

When you run `git push`, you'll be asked to authenticate:

**Option A: Personal Access Token (Recommended)**
1. Go to GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Give it a name like "MCP Agent Upload"
4. Select scopes: **repo** (full control)
5. Click "Generate token"
6. **Copy the token** (you won't see it again!)
7. When prompted for password, paste the token instead

**Option B: GitHub CLI**
```cmd
gh auth login
```

### Step 7: Verify Upload

1. Go to your GitHub repository page
2. You should see all your files
3. Click on `mcp_server_telegram_sse_server.py`
4. Copy the URL from your browser - this is your **MCP SSE Server file link**

## 🔗 Your MCP SSE Server File Link

After uploading, your link will be:
```
https://github.com/YOUR_USERNAME/YOUR_REPO_NAME/blob/main/mcp_server_telegram_sse_server.py
```

## ⚠️ Important Notes

1. **Before pushing**, update these files with your actual GitHub username and repo name:
   - `README.md` (search for "YOUR_USERNAME/YOUR_REPO")
   - `mcp_server_telegram_sse_server.py` (in the header comment)

2. **If you get "repository not found" error:**
   - Check that you typed the repository name correctly
   - Make sure the repository exists on GitHub
   - Verify your GitHub username is correct

3. **If you get authentication errors:**
   - Use a Personal Access Token instead of password
   - Make sure the token has "repo" permissions

## 🚀 Quick Command Summary

```cmd
cd "C:\Users\surya\OneDrive\Desktop\week-8\S8 Share"
git init
git add .
git commit -m "Initial commit: MCP Agent with SSE Server"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git push -u origin main
```

## ✅ Verification Checklist

After pushing, verify:
- [ ] All files are visible on GitHub
- [ ] `mcp_server_telegram_sse_server.py` is accessible
- [ ] No credentials or secrets are visible
- [ ] README.md displays correctly
- [ ] You can click on the SSE server file and see the code

## 🆘 Troubleshooting

### Error: "fatal: not a git repository"
**Solution:** Make sure you're in the "S8 Share" folder and run `git init` first

### Error: "remote origin already exists"
**Solution:** Remove and re-add:
```cmd
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
```

### Error: "failed to push some refs"
**Solution:** If GitHub created a README, pull first:
```cmd
git pull origin main --allow-unrelated-histories
git push -u origin main
```

### Files not showing up
**Solution:** Check `.gitignore` - some files are intentionally excluded (like credentials)

## 📝 Next Steps

1. Share the GitHub link to `mcp_server_telegram_sse_server.py` with your trainer
2. Make sure the repository is accessible (public or give trainer access)
3. Verify the link works when clicked

