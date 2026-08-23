from flask import Flask, render_template, request, jsonify
import os
import json
from dotenv import load_dotenv

from anthropic import Anthropic

load_dotenv()

app = Flask(__name__)
client = Anthropic()

# =============================================================================
# BRAND CONFIG
# In v1 this is a single hardcoded brand (Brian / Broadcasting Your Side
# Hustle). When Freedomcast Media adds client accounts, this becomes a
# lookup by client_id instead of a flat module-level dict - but every other
# part of the code already reads FROM this object, so that swap won't
# require touching fetch/generate/route logic.
# =============================================================================
BRAND_CONFIG = {
    "brand_name": "Broadcasting Your Side Hustle",
    "host_name": "Brian",
    "youtube_channel_id": "UCZAgz0SiUFiKsq6Cp_KRe6g",
    "cta_url": "https://broadcastingyoursidehustle.com/platforms",
    "platforms": {
        "facebook": {
            "max_chars": 4000,
            "tone": "Casual, conversational, pattern-interrupt hook questions, energetic, humble asks for engagement",
            "hashtags": 0,
            "emoji": "light - 1-2 emoji max, only where they add emphasis, never decorative",
            "example": "New episode is live! When you were a kid how old were you when your parents sat you down and told you about assets vs. liabilities?"
        },
        "instagram": {
            "max_chars": 2200,
            "tone": "Direct claim opener, mission-driven, engagement bait in comments, confident",
            "hashtags": "3-5",
            "emoji": "strategic",
            "example": "The best marketing system for your side hustle is a podcast....period."
        },
        "linkedin": {
            "max_chars": 3000,
            "tone": "Professional, thought leadership, data-driven, educational",
            "hashtags": "4-6",
            "emoji": "minimal",
            "example": "E-learning continues to grow, especially with AI advancements. People crave more than just content."
        }
    }
}

# Backward-compatible aliases used elsewhere in this file
YOUTUBE_CHANNEL_ID = BRAND_CONFIG["youtube_channel_id"]
CTA_URL = BRAND_CONFIG["cta_url"]
PLATFORM_SPECS = BRAND_CONFIG["platforms"]

from youtube_transcript_api import YouTubeTranscriptApi
import re

def extract_video_id(youtube_url):
    """Extract the video ID from various YouTube URL formats"""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, youtube_url)
        if match:
            return match.group(1)
    return None

def fetch_youtube_transcript(youtube_url):
    """Fetch transcript using youtube-transcript-api (lighter weight, less likely to trigger bot detection than yt-dlp)"""
    try:
        video_id = extract_video_id(youtube_url)
        if not video_id:
            return None, "Could not extract video ID from URL"

        ytt_api = YouTubeTranscriptApi()
        fetched_transcript = ytt_api.fetch(video_id)
        transcript = " ".join([snippet.text for snippet in fetched_transcript])

        if not transcript or len(transcript.strip()) < 20:
            return None, "Transcript was empty or too short to use"

        # youtube-transcript-api doesn't give us the video title,
        # so we use a generic placeholder
        video_title = f"Episode ({video_id})"

        return transcript, video_title

    except Exception as e:
        return None, f"Error fetching transcript: {str(e)}"

def generate_platform_posts(transcript, video_title):
    """Generate platform-specific posts using Claude API"""
    
    prompt = f"""You are Brian, the host of "Broadcasting Your Side Hustle" - a podcast for helping side hustlers start a client attraction podcast.

Video Title: {video_title}

Transcript:
{transcript[:3000]}  # Use first 3000 chars to stay within API limits

Generate EXACTLY 3 social media posts optimized for each platform below. CRITICAL:
1. Match Brian's voice exactly as shown in the examples
2. Include the CTA link: {CTA_URL}
3. Stay within character limits
4. Use appropriate emoji and hashtag counts
5. NEVER use ALL CAPS words or phrases anywhere, on any platform - it reads as immature

Platform Requirements:

FACEBOOK (max {PLATFORM_SPECS['facebook']['max_chars']} chars):
- Tone: {PLATFORM_SPECS['facebook']['tone']}
- Use pattern interrupt questions
- Convey energy through word choice and sentence rhythm, not ALL CAPS
- NEVER use all-caps words or phrases
- Ask for shares/subscribes humbly
- Emoji: {PLATFORM_SPECS['facebook']['emoji']}
- NO hashtags
- Example voice: {PLATFORM_SPECS['facebook']['example']}

INSTAGRAM (max {PLATFORM_SPECS['instagram']['max_chars']} chars):
- Tone: {PLATFORM_SPECS['instagram']['tone']}
- Start with bold, direct statement
- Include mission language
- Ask questions in comments section
- Use {PLATFORM_SPECS['instagram']['hashtags']} relevant hashtags
- Strategic emoji
- Example voice: {PLATFORM_SPECS['instagram']['example']}

LINKEDIN (max {PLATFORM_SPECS['linkedin']['max_chars']} chars):
- Tone: {PLATFORM_SPECS['linkedin']['tone']}
- Lead with insight or data point
- Professional language, NO slang
- Include {PLATFORM_SPECS['linkedin']['hashtags']} industry hashtags
- Minimal emoji (0-1 max)
- Example voice: {PLATFORM_SPECS['linkedin']['example']}

Return response as valid JSON only (no markdown, no backticks):
{{
  "facebook": "post text here",
  "instagram": "post text here",
  "linkedin": "post text here",
  "cost_tokens": estimated_tokens
}}"""

    try:
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=3000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        if response.stop_reason == "max_tokens":
            return None, "Claude response was cut off (ran out of token budget). Try a shorter transcript or increase max_tokens."

        # Find the text block (Sonnet 5 may return a thinking block first)
        response_text = None
        for block in response.content:
            if block.type == "text":
                response_text = block.text.strip()
                break

        if response_text is None:
            return None, "No text content in Claude response"
        
        # Parse JSON
        posts = json.loads(response_text)
        
        # Calculate actual cost (Sonnet 3.5: $3 per 1M input, $15 per 1M output tokens)
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = (input_tokens / 1_000_000 * 3) + (output_tokens / 1_000_000 * 15)
        
        posts['cost'] = round(cost, 4)
        posts['input_tokens'] = input_tokens
        posts['output_tokens'] = output_tokens
        
        return posts, None
        
    except json.JSONDecodeError as e:
        return None, f"JSON parsing error: {str(e)}"
    except Exception as e:
        return None, f"Claude API error: {str(e)}"

@app.route('/')
def index():
    """Serve the main dashboard"""
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate():
    """API endpoint to generate posts from YouTube link OR pasted transcript"""
    data = request.json
    youtube_url = data.get('youtube_url', '').strip()
    manual_transcript = data.get('manual_transcript', '').strip()
    manual_title = data.get('manual_title', '').strip()

    if manual_transcript:
        # User pasted the transcript directly - skip fetching entirely
        transcript = manual_transcript
        video_title = manual_title if manual_title else "Episode (manual entry)"
    elif youtube_url:
        # Try automatic fetch (works locally, often blocked on cloud hosts like Railway)
        transcript, title_or_error = fetch_youtube_transcript(youtube_url)
        if transcript is None:
            return jsonify({'error': title_or_error, 'suggest_manual': True}), 400
        video_title = title_or_error
    else:
        return jsonify({'error': 'YouTube URL or pasted transcript required'}), 400

    # Generate posts
    posts, error = generate_platform_posts(transcript, video_title)

    if error:
        return jsonify({'error': error}), 400

    return jsonify(posts)

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
