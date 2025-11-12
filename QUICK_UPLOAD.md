# 🚀 Quick Upload to GitHub (3 Steps)

## Method 1: Using the Batch Script (Easiest)

1. **Double-click** `upload_to_github.bat`
2. **Enter your GitHub repository URL** when prompted
   - Format: `https://github.com/YOUR_USERNAME/YOUR_REPO.git`
   - Example: `https://github.com/johndoe/mcp-agent-project.git`
3. **Authenticate** when asked (use Personal Access Token)

**Done!** ✅

---

## Method 2: Manual Commands

### Step 1: Create GitHub Repository
1. Go to [github.com](https://github.com) → Click **"+"** → **"New repository"**
2. Name it (e.g., `mcp-agent-project`)
3. Click **"Create repository"**
4. **Copy the repository URL** (e.g., `https://github.com/username/repo.git`)

### Step 2: Open Command Prompt
- Press `Win + R` → Type `cmd` → Press Enter
- Navigate to project:
  ```cmd
  cd "C:\Users\surya\OneDrive\Desktop\week-8\S8 Share"
  ```

### Step 3: Run These Commands
```cmd
git init
git add .
git commit -m "Initial commit: MCP Agent with SSE Server"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

**Replace `YOUR_USERNAME/YOUR_REPO` with your actual values!**

---

## 🔑 Authentication

When `git push` asks for credentials:

1. **Username:** Your GitHub username
2. **Password:** Use a **Personal Access Token** (not your GitHub password)

### How to Get Personal Access Token:
1. GitHub → Your Profile → **Settings**
2. **Developer settings** (bottom left)
3. **Personal access tokens** → **Tokens (classic)**
4. **Generate new token (classic)**
5. Name: `MCP Agent Upload`
6. Select scope: **✅ repo** (full control)
7. **Generate token**
8. **Copy the token** (you won't see it again!)
9. Paste it as the password when prompted

---

## ✅ Verify Upload

1. Go to your GitHub repository
2. You should see all files
3. Click `mcp_server_telegram_sse_server.py`
4. Copy the URL from browser
5. **This is your MCP SSE Server file link!**

**Link format:**
```
https://github.com/YOUR_USERNAME/YOUR_REPO/blob/main/mcp_server_telegram_sse_server.py
```

---

## 🆘 Troubleshooting

### "remote origin already exists"
```cmd
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
```

### "authentication failed"
- Use Personal Access Token, not password
- Make sure token has "repo" scope

### "repository not found"
- Check the URL is correct
- Make sure repository exists on GitHub
- Verify your username is correct

---

## 📝 Before Uploading

**Update these files with your actual GitHub info:**

1. **README.md** - Line 9: Replace `YOUR_USERNAME/YOUR_REPO`
2. **mcp_server_telegram_sse_server.py** - Line 9: Replace `YOUR_USERNAME/YOUR_REPO`

Then upload!

