# Deployment Quick Start

## Step 1: Create GitHub Account (if you don't have one)

1. Go to [github.com/signup](https://github.com/signup)
2. Create account with email
3. Verify email
4. Note your username

## Step 2: Create GitHub Repository

1. Go to [github.com/new](https://github.com/new)
2. Repository name: `freedomcast-content-engine`
3. Description: "AI social media generator for podcast episodes"
4. Public or Private (your choice)
5. Click "Create repository"

## Step 3: Push Code to GitHub

Copy/paste these commands in your terminal (from the `freedomcast-content-engine` folder):

```bash
git init
git add .
git commit -m "Initial commit: AI podcast social media generator"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/freedomcast-content-engine.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

## Step 4: Get Claude API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Sign in or create account
3. Click "API Keys" in left sidebar
4. Click "Create Key"
5. Copy the key (it starts with `sk-ant-`)
6. **Store it somewhere safe** — you'll need it for Railway

## Step 5: Deploy to Railway

1. Go to [railway.app](https://railway.app)
2. Click "Start New Project"
3. Select "Deploy from GitHub repo"
4. Authorize Railway to access your GitHub
5. Select `freedomcast-content-engine` repo
6. Railway auto-builds and deploys (wait 2-3 minutes)
7. Once deployed, go to "Variables" tab in Railway dashboard
8. Add new variable:
   - Name: `ANTHROPIC_API_KEY`
   - Value: Paste your Claude API key from Step 4
9. Click "Redeploy" after adding the key
10. Your live URL appears in Railway dashboard

## Step 6: Test Your Live App

1. Copy your Railway URL (e.g., `https://freedomcast-content-engine-production.up.railway.app`)
2. Paste a "Broadcasting Your Side Hustle" YouTube link
3. Click "Generate Posts"
4. Verify posts appear

---

**Total time:** ~10 minutes  
**Cost:** $0 (Railway free tier + Claude API pay-as-you-go)

---

## Monitoring & Maintenance

**Check API costs:**
- Railway dashboard shows logs and resource usage
- [console.anthropic.com](https://console.anthropic.com) shows API usage and billing

**Update code:**
```bash
git add .
git commit -m "Your changes"
git push origin main
```
Railway auto-deploys on push.

**Troubleshooting:**
- Railway dashboard logs show errors
- Check `.env` variables are set correctly
- Ensure API key has valid credits

---

Need help? Check the main README.md for troubleshooting.
