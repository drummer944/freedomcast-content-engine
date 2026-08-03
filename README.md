# Freedomcast Content Engine

AI-powered content generation engine — v1 generates platform-specific social media posts from YouTube podcast episodes. Built as the foundation for Freedomcast Media's broader AI marketing suite (future: scheduling, auto-posting, video clip creation, multi-client brand voice).

## Features

✅ **YouTube Transcript Extraction** - Automatically fetch transcripts from YouTube episodes  
✅ **Platform-Specific Generation** - Generate optimized posts for Facebook, Instagram, and LinkedIn  
✅ **Brand Voice Matching** - Posts match Brian's communication style across platforms  
✅ **Cost Tracking** - See API costs for each generation  
✅ **Copy-to-Clipboard** - One-click post copying  
✅ **Manual Posting** - v1 uses manual posting (no OAuth integrations)  

## Tech Stack

- **Backend:** Python 3.9+ with Flask
- **Transcript Fetching:** yt-dlp
- **AI:** Claude API (Sonnet 3.5)
- **Hosting:** Railway
- **Frontend:** HTML + Vanilla JavaScript

## Prerequisites

1. **Python 3.9+** installed locally
2. **Claude API Key** from [console.anthropic.com](https://console.anthropic.com)
3. **GitHub Account** for version control and Railway deployment
4. **Railway Account** (free tier) for hosting

## Local Setup

### 1. Clone and install dependencies

```bash
cd freedomcast-content-engine
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set up environment variables

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your_api_key_here
FLASK_ENV=development
```

Get your API key from [console.anthropic.com](https://console.anthropic.com).

### 3. Run locally

```bash
python app.py
```

Visit `http://localhost:5000` in your browser.

### 4. Test with a YouTube link

Paste any "Broadcasting Your Side Hustle" episode URL and click "Generate Posts".

Example: `https://www.youtube.com/watch?v=...`

## Deployment to Railway

### 1. Push code to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/freedomcast-content-engine.git
git push -u origin main
```

### 2. Deploy to Railway

1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub (authorize)
3. Click "New Project" → "Deploy from GitHub repo"
4. Select `freedomcast-content-engine` repository
5. Railway auto-detects Flask and deploys
6. Add environment variable in Railway dashboard:
   - Key: `ANTHROPIC_API_KEY`
   - Value: Your Claude API key
7. Click "Deploy" — live in ~2 minutes

Your app URL: `https://freedomcast-content-engine-production.up.railway.app` (or custom domain)

## API Costs

**Claude Sonnet 3.5 Pricing:**
- Input: $3 per 1M tokens
- Output: $15 per 1M tokens

**Typical cost per episode:** $0.50-$1.50 (depends on transcript length)

**Monthly budget:** $50 covers ~40-60 episodes

## Usage

1. **Paste YouTube link** → Platform-specific posts generate automatically
2. **Review posts** in dashboard
3. **Copy each post** to clipboard
4. **Paste to Facebook, Instagram, LinkedIn** manually
   - Or use Buffer/Later for scheduling

## Platform Voice Reference

### Facebook
- Pattern interrupt questions
- Energetic tone (!!!)
- Humble engagement asks
- Heavy emoji use
- NO hashtags

Example: "NEW PODCAST ALERT!!! When you were a kid..."

### Instagram
- Direct, bold opener
- Mission-driven language
- Comment engagement bait
- 3-5 strategic hashtags

Example: "The best marketing system for your side hustle is a podcast....period."

### LinkedIn
- Data-driven insights
- Professional tone
- Industry hashtags (4-6)
- Minimal emoji
- Thought leadership angle

Example: "E-learning continues to grow, especially with AI advancements..."

## Troubleshooting

**"No captions available"**
- Ensure the YouTube video has auto-generated or manual captions enabled
- Some videos disable captions intentionally

**"Claude API error"**
- Verify `ANTHROPIC_API_KEY` is correct
- Check API credits at [console.anthropic.com](https://console.anthropic.com)

**"yt-dlp error"**
- Update: `pip install --upgrade yt-dlp`
- Some videos may have download restrictions

## Future Roadmap

- [ ] Direct OAuth posting to platforms
- [ ] Schedule posts for specific times
- [ ] A/B testing different voice variations
- [ ] X (Twitter) integration
- [ ] Analytics dashboard
- [ ] Multi-client support

## Support

Questions? Reach out to [your contact method].

---

**Broadcasting Your Side Hustle** — Help 100,000 side hustlers start their podcast. 🚀
