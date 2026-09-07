from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import json
import uuid
from dotenv import load_dotenv
from anthropic import Anthropic
from youtube_transcript_api import YouTubeTranscriptApi
import re

from quote_card import generate_quote_card

load_dotenv()

app = Flask(__name__)
client = Anthropic()

GENERATED_IMAGES_DIR = os.path.join(os.path.dirname(__file__), "static", "generated")
os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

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

YOUTUBE_CHANNEL_ID = BRAND_CONFIG["youtube_channel_id"]
CTA_URL = BRAND_CONFIG["cta_url"]
PLATFORM_SPECS = BRAND_CONFIG["platforms"]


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
    """Fetch transcript using youtube-transcript-api. Works reliably from
    a home IP; YouTube frequently blocks cloud-host IPs (Railway, AWS,
    etc.), which is why the app also offers a manual paste fallback."""
    try:
        video_id = extract_video_id(youtube_url)
        if not video_id:
            return None, "Could not extract video ID from URL"

        ytt_api = YouTubeTranscriptApi()
        fetched_transcript = ytt_api.fetch(video_id)
        transcript = " ".join([snippet.text for snippet in fetched_transcript])

        if not transcript or len(transcript.strip()) < 20:
            return None, "Transcript was empty or too short to use"

        video_title = f"Episode ({video_id})"
        return transcript, video_title

    except Exception as e:
        return None, f"Error fetching transcript: {str(e)}"


def generate_platform_posts(transcript, video_title):
    """Generate platform-specific posts AND identify the single most
    quotable/shareable line from the transcript, using Claude API"""

    prompt = f"""You are {BRAND_CONFIG['host_name']}, the host of "{BRAND_CONFIG['brand_name']}" - a podcast for helping side hustlers start a client attraction podcast.

Video Title: {video_title}

Transcript:
{transcript[:3000]}

Generate EXACTLY 3 social media posts optimized for each platform below, AND identify the single most quotable, shareable line from this episode. CRITICAL:
1. Match {BRAND_CONFIG['host_name']}'s voice exactly as shown in the examples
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

VIRAL QUOTE SELECTION:
Identify the single most quotable, punchy, shareable line from this transcript - the kind of line that would work well as a standalone graphic. It should be:
- Short enough to read in 2-3 seconds (ideally under 15 words)
- A bold claim, pattern interrupt, or contrarian statement
- Understandable completely out of context (no "this" or "that" referring to something earlier)
- In {BRAND_CONFIG['host_name']}'s voice
You may lightly tighten the wording from the transcript for punch and clarity, but preserve the original meaning and don't fabricate a claim that wasn't made.

Return your response using EXACTLY this format, with these exact delimiter lines (no markdown, no backticks, no extra commentary before or after):

===FACEBOOK===
(the Facebook post text goes here)
===INSTAGRAM===
(the Instagram post text goes here)
===LINKEDIN===
(the LinkedIn post text goes here)
===VIRAL_QUOTE===
(the single most quotable line goes here)
===END==="""

    try:
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=3000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        if response.stop_reason == "max_tokens":
            return None, "Claude response was cut off (ran out of token budget). Try a shorter transcript."

        response_text = None
        for block in response.content:
            if block.type == "text":
                response_text = block.text.strip()
                break

        if not response_text:
            return None, "Claude returned an empty response. This is usually transient - try generating again."

        # Parse the delimiter-based format instead of JSON - this is
        # immune to the JSON-breaking-on-internal-quotes problem that
        # plagued the previous approach, since post text routinely
        # contains quotation marks, apostrophes, etc.
        def extract_section(text, start_marker, end_marker):
            try:
                start = text.index(start_marker) + len(start_marker)
                end = text.index(end_marker, start)
                return text[start:end].strip()
            except ValueError:
                return None

        facebook_text = extract_section(response_text, "===FACEBOOK===", "===INSTAGRAM===")
        instagram_text = extract_section(response_text, "===INSTAGRAM===", "===LINKEDIN===")
        linkedin_text = extract_section(response_text, "===LINKEDIN===", "===VIRAL_QUOTE===")
        viral_quote_text = extract_section(response_text, "===VIRAL_QUOTE===", "===END===")

        if not all([facebook_text, instagram_text, linkedin_text, viral_quote_text]):
            return None, "Could not parse Claude's response into the expected sections. Try generating again."

        posts = {
            "facebook": facebook_text,
            "instagram": instagram_text,
            "linkedin": linkedin_text,
            "viral_quote": viral_quote_text,
        }

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = (input_tokens / 1_000_000 * 3) + (output_tokens / 1_000_000 * 15)

        posts['cost'] = round(cost, 4)
        posts['input_tokens'] = input_tokens
        posts['output_tokens'] = output_tokens

        return posts, None

    except Exception as e:
        return None, f"Claude API error: {str(e)}"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def generate():
    """Generate platform posts AND a branded quote card image for the
    most quotable line, from a YouTube link OR pasted transcript"""
    data = request.json
    youtube_url = data.get('youtube_url', '').strip()
    manual_transcript = data.get('manual_transcript', '').strip()
    manual_title = data.get('manual_title', '').strip()

    if manual_transcript:
        transcript = manual_transcript
        video_title = manual_title if manual_title else "Episode (manual entry)"
    elif youtube_url:
        transcript, title_or_error = fetch_youtube_transcript(youtube_url)
        if transcript is None:
            return jsonify({'error': title_or_error, 'suggest_manual': True}), 400
        video_title = title_or_error
    else:
        return jsonify({'error': 'YouTube URL or pasted transcript required'}), 400

    posts, error = generate_platform_posts(transcript, video_title)

    if error:
        return jsonify({'error': error}), 400

    # Generate the branded quote card image for the selected viral line
    viral_quote = posts.get('viral_quote', '').strip()
    if viral_quote:
        try:
            image_filename = f"{uuid.uuid4().hex}.png"
            image_path = os.path.join(GENERATED_IMAGES_DIR, image_filename)
            generate_quote_card(viral_quote, image_path, host_name=BRAND_CONFIG['host_name'])
            posts['quote_image_url'] = f"/static/generated/{image_filename}"
        except Exception as e:
            # Image generation failure shouldn't break the whole response -
            # the text posts are still valuable on their own.
            posts['quote_image_error'] = str(e)

    return jsonify(posts)


@app.route('/static/generated/<path:filename>')
def serve_generated_image(filename):
    return send_from_directory(GENERATED_IMAGES_DIR, filename)


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
