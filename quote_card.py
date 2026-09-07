"""
Quote card generator for Broadcasting Your Side Hustle.

Generates on-brand square (1080x1080) quote card images following the
brand guide: dark charcoal background, bold white typography (Anton),
Broadcasting Blue and Side Hustle Green accents, subtle logo placement.

This is pure code-based image generation (Pillow) - no AI image API
calls, no per-image cost, fully deterministic and on-brand every time.
"""

from PIL import Image, ImageDraw, ImageFont
import textwrap
import os

# Brand constants (from Broadcasting Your Side Hustle Visual Brand Guide v1.0)
BROADCASTING_BLUE = (13, 91, 145)      # #0D5B91
SIDE_HUSTLE_GREEN = (37, 183, 42)      # #25B72A
CHARCOAL_DARK = (8, 8, 8)              # near #050505
CHARCOAL_LIGHT = (21, 21, 21)          # near #151515
WHITE = (255, 255, 255)

CANVAS_SIZE = (1080, 1080)

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "brand-assets")
FONT_HEADLINE = os.path.join(ASSETS_DIR, "fonts", "Anton-Regular.ttf")
FONT_ACCENT = os.path.join(ASSETS_DIR, "fonts", "ArchivoBlack-Regular.ttf")
LOGO_PATH = os.path.join(ASSETS_DIR, "logo_transparent.png")


def create_gradient_background(size, color_top_left, color_bottom_right, base_color):
    """Dark charcoal base with a subtle diagonal blue-to-green glow in the
    corners, per brand guide's 'dark background + strategic accent' rule.
    Built with numpy distance fields for a smooth, artifact-free glow."""
    import numpy as np

    width, height = size
    yy, xx = np.mgrid[0:height, 0:width]

    # Distance from top-left corner and bottom-right corner, normalized
    dist_tl = np.sqrt(xx**2 + yy**2) / np.sqrt(width**2 + height**2)
    dist_br = np.sqrt((width - xx) ** 2 + (height - yy) ** 2) / np.sqrt(width**2 + height**2)

    # Glow falls off with distance, capped low so it stays subtle/accent-like
    glow_tl = np.clip(1 - dist_tl * 1.8, 0, 1) * 0.22
    glow_br = np.clip(1 - dist_br * 1.8, 0, 1) * 0.22

    base = np.array(base_color, dtype=float)
    tl = np.array(color_top_left, dtype=float)
    br = np.array(color_bottom_right, dtype=float)

    result = np.zeros((height, width, 3), dtype=float)
    for c in range(3):
        result[:, :, c] = base[c] + glow_tl * (tl[c] - base[c]) + glow_br * (br[c] - base[c])

    result = np.clip(result, 0, 255).astype(np.uint8)
    return Image.fromarray(result, "RGB")


def fit_text_to_width(draw, text, font_path, max_width, max_font_size, min_font_size=40):
    """Binary-search-ish shrink: find the largest font size where the
    wrapped text still fits within max_width (per line) using a
    reasonable number of lines."""
    font_size = max_font_size
    while font_size > min_font_size:
        font = ImageFont.truetype(font_path, font_size)
        # Estimate chars-per-line from average character width
        avg_char_width = font.getlength("A") * 0.85 or 1
        chars_per_line = max(1, int(max_width / avg_char_width))
        wrapped = textwrap.fill(text, width=chars_per_line)
        lines = wrapped.split("\n")

        # Check actual rendered width of the longest line
        max_line_width = max(draw.textlength(line, font=font) for line in lines)
        if max_line_width <= max_width and len(lines) <= 6:
            return font, wrapped, lines
        font_size -= 4

    font = ImageFont.truetype(font_path, min_font_size)
    avg_char_width = font.getlength("A") * 0.85 or 1
    chars_per_line = max(1, int(max_width / avg_char_width))
    wrapped = textwrap.fill(text, width=chars_per_line)
    return font, wrapped, wrapped.split("\n")


def generate_quote_card(quote_text, output_path, host_name="Brian", accent_word=None):
    """
    Generate a single on-brand quote card image.

    quote_text: the quotable line pulled from the transcript
    output_path: where to save the resulting PNG
    accent_word: optional single word/phrase within the quote to render
                 in Side Hustle Green instead of white, for emphasis
                 (per brand guide's color-hierarchy text strategy)
    """
    img = create_gradient_background(CANVAS_SIZE, BROADCASTING_BLUE, SIDE_HUSTLE_GREEN, CHARCOAL_DARK)
    draw = ImageDraw.Draw(img)

    width, height = CANVAS_SIZE
    margin = 90
    max_text_width = width - (margin * 2)

    # Opening quote mark accent (brand green, per "important words" rule)
    quote_mark_font = ImageFont.truetype(FONT_HEADLINE, 140)
    draw.text((margin - 10, 60), "\u201C", font=quote_mark_font, fill=SIDE_HUSTLE_GREEN)

    # Fit and render the main quote in bold white Anton, per brand typography rules
    font, wrapped_text, lines = fit_text_to_width(
        draw, quote_text.upper(), FONT_HEADLINE, max_text_width, max_font_size=88, min_font_size=44
    )

    line_heights = []
    total_text_height = 0
    line_spacing = 1.15
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        h = bbox[3] - bbox[1]
        line_heights.append(h)
        total_text_height += h * line_spacing

    # Vertically center the quote block in the canvas
    start_y = (height - total_text_height) / 2

    current_y = start_y
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        line_width = bbox[2] - bbox[0]
        x = (width - line_width) / 2
        draw.text((x, current_y), line, font=font, fill=WHITE)
        current_y += line_heights[i] * line_spacing

    # Bottom accent bar (blue-to-green), echoing the brand guide's divider bar
    bar_height = 10
    bar_y = height - 130
    for x in range(margin, width - margin):
        t = (x - margin) / (width - margin * 2)
        r = int(BROADCASTING_BLUE[0] + (SIDE_HUSTLE_GREEN[0] - BROADCASTING_BLUE[0]) * t)
        g = int(BROADCASTING_BLUE[1] + (SIDE_HUSTLE_GREEN[1] - BROADCASTING_BLUE[1]) * t)
        b = int(BROADCASTING_BLUE[2] + (SIDE_HUSTLE_GREEN[2] - BROADCASTING_BLUE[2]) * t)
        draw.line([(x, bar_y), (x, bar_y + bar_height)], fill=(r, g, b))

    # Host attribution line, small Montserrat below the bar
    attribution_font = ImageFont.truetype(FONT_ACCENT, 30)
    attribution_text = f"— {host_name}, Broadcasting Your Side Hustle"
    bbox = draw.textbbox((0, 0), attribution_text, font=attribution_font)
    attr_width = bbox[2] - bbox[0]
    draw.text(((width - attr_width) / 2, bar_y + 25), attribution_text, font=attribution_font, fill=(200, 200, 200))

    # Logo, small, lower-left per brand guide (5-10% of composition)
    # Positioned with clear spacing above the gradient bar so it never overlaps.
    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        logo_target_width = int(width * 0.09)
        ratio = logo_target_width / logo.width
        logo_resized = logo.resize((logo_target_width, int(logo.height * ratio)))
        logo_gap_above_bar = 20
        logo_y = bar_y - logo_gap_above_bar - logo_resized.height
        img.paste(logo_resized, (margin - 10, logo_y), logo_resized)

    img.save(output_path, "PNG")
    return output_path


if __name__ == "__main__":
    # Quick standalone test
    test_quote = "You don't need a better logo. You need to own your hole."
    generate_quote_card(test_quote, "/home/claude/brand-assets/test_card.png")
    print("Saved test card")
