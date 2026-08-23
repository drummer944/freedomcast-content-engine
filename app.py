from flask import Flask, render_template, request, jsonify
import os
import json
from dotenv import load_dotenv
import yt_dlp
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

def fetch_youtube_transcript(youtube_url):
    """Fetch transcript from YouTube video using yt-dlp.

    yt-dlp's extract_info only returns caption URLs/metadata, not the
    actual text. We have to request the json3 caption format, download
    it, then parse the text out of the JSON structure.
    """
    import urllib.request

    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_url, download=False)
            video_title = info.get('title', 'Unknown')

            # Prefer manual subtitles, fall back to automatic captions
            subtitles = info.get('subtitles', {}) or {}
            auto_captions = info.get('automatic_captions', {}) or {}

            caption_tracks = subtitles.get('en') or auto_captions.get('en')

            if not caption_tracks:
                # Fall back to first available language
                all_tracks = subtitles or auto_captions
                if not all_tracks:
                    return None, "No captions available for this video"
                first_lang = list(all_tracks.keys())[0]
                caption_tracks = all_tracks[first_lang]

            # Find a json3 format track (easiest to parse); fall back to any
            track_url = None
            for track in caption_tracks:
                if track.get('ext') == 'json3':
                    track_url = track['url']
                    break
            if not track_url:
                track_url = caption_tracks[0]['url']
                track_ext = caption_tracks[0].get('ext', 'json3')
            else:
                track_ext = 'json3'

            # Download the caption file
            with urllib.request.urlopen(track_url) as response:
                raw_data = response.read().decode('utf-8')

            transcript = parse_caption_text(raw_data, track_ext)

            if not transcript or len(transcript.strip()) < 20:
                return None, "Captions were empty or too short to use"

            return transcript, video_title

    except Exception as e:
        return None, f"Error fetching transcript: {str(e)}"


def parse_caption_text(raw_data, ext):
    """Parse caption file content into plain text based on format."""
    if ext == 'json3':
        data = json.loads(raw_data)
        lines = []
        for event in data.get('events', []):
            for seg in event.get('segs', []) or []:
                text = seg.get('utf8', '')
                if text:
                    lines.append(text)
        return "".join(lines).replace('\n', ' ').strip()

    elif ext in ('vtt', 'srv1', 'srv2', 'srv3', 'ttml'):
        # Basic fallback: strip tags/timestamps, keep text lines
        import re
        text_lines = []
        for line in raw_data.splitlines():
            line = line.strip()
            if not line:
                continue
            if '-->' in line or line.isdigit():
                continue
            if line.startswith('WEBVTT') or line.startswith('<'):
                continue
            clean = re.sub(r'<[^>]+>', '', line)
            if clean:
                text_lines.append(clean)
        return " ".join(text_lines).strip()

    else:
        # Unknown format, return raw as last resort
        return raw_data.strip()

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
    """API endpoint to generate posts from YouTube link"""
    data = request.json
    youtube_url = data.get('youtube_url')
    
    if not youtube_url:
        return jsonify({'error': 'YouTube URL required'}), 400
    
    # Fetch transcript
    transcript, title_or_error = fetch_youtube_transcript(youtube_url)
    
    if transcript is None:
        return jsonify({'error': title_or_error}), 400
    
    # Generate posts
    posts, error = generate_platform_posts(transcript, title_or_error)
    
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
