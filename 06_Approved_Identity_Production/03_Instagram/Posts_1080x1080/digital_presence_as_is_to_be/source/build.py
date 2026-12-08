"""Build the 1080x1080 AETHRA AS IS / TO BE Instagram post SVG from approved brand masters."""
from pathlib import Path
import base64
import html
import json
import re
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
IG_DIR = OUT.parents[1]
PROD = IG_DIR.parent

MASTER = IG_DIR / 'Templates' / 'instagram_post_template_editable.svg'
TOKENS = PROD / '02_Design_System' / 'design_tokens.json'
ILLUS = OUT / 'assets' / 'owner_split_illustration.png'

C = {k: v['value'] for k, v in json.loads(TOKENS.read_text(encoding='utf-8'))['color'].items()}
COPY = json.loads((HERE / 'content.ar.json').read_text(encoding='utf-8'))

FONT_SPECS = [
    ('IBM Plex Sans Arabic', 400, 'IBMPlexSansArabic-Regular.ttf'),
    ('IBM Plex Sans Arabic', 600, 'IBMPlexSansArabic-SemiBold.ttf'),
    ('Space Grotesk', 600, 'SpaceGrotesk-600.ttf'),
    ('Inter', 500, 'Inter-500.ttf'),
    ('IBM Plex Mono', 500, 'IBMPlexMono-500.ttf'),
]
FONT_CSS = '\n'.join(
    f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
    f"src:url(data:font/ttf;base64,{base64.b64encode((OUT / 'assets' / 'fonts' / file).read_bytes()).decode()}) format('truetype');}}"
    for family, weight, file in FONT_SPECS
)

original = MASTER.read_text(encoding='utf-8')
gradient = re.search(r'<linearGradient\b.*?</linearGradient>', original, re.S).group()
logo_groups = re.findall(r'<g\b.*?</g>', original, re.S)
assert len(logo_groups) == 2
LOGO = '<g id="aethra-original-header" data-origin="approved-template">' + ''.join(logo_groups) + '</g>'


def esc(s):
    return html.escape(str(s), quote=True)


def data_uri_png(p: Path) -> str:
    return 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode()


def tx(key, value, x, y, size=24, weight=400, color='ink', rtl=True, anchor=None, family=None, zone=(64, 56, 1016, 1024), spacing=0):
    family = family or ('IBM Plex Sans Arabic' if rtl else 'IBM Plex Mono')
    anchor = anchor or ('start' if rtl else 'end')
    direction = 'rtl' if rtl else 'ltr'
    fill = C.get(color, color)
    return (
        f'<text data-copy-key="{esc(key)}" data-zone="{",".join(map(str, zone))}" '
        f'x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" direction="{direction}" '
        f'style="unicode-bidi:plaintext" letter-spacing="{spacing}">{esc(value)}</text>'
    )


def build():
    with Image.open(ILLUS) as im:
        iw, ih = im.size

    # Split card geometry inside 1080x1080 approved outer frame (48px margin, 88px content margin)
    card_x, card_y, card_w, card_h = 88, 364, 904, 564
    header_h = 52
    footer_h = 78
    illus_y = card_y + header_h          # 416
    illus_h = card_h - header_h - footer_h  # 434
    footer_y = card_y + card_h - footer_h   # 850
    mid_x = card_x + card_w / 2          # 540

    # Place 1376x768 illustration proportionally at width=904 (height=504.55)
    # Shift slightly upward (-40px) inside the 434px clip viewport to trim empty top wall while preserving full heads & desk items
    placed_w = card_w
    placed_h = placed_w * ih / iw
    placed_y = illus_y - 40

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080" lang="ar">',
        '<title>AETHRA — Digital Presence (AS IS / TO BE)</title>',
        '<desc>Square AETHRA Instagram post communicating the operational contrast between operating without a website/app versus with a clean digital product.</desc>',
        '<defs>',
        gradient,
        f'<style>{FONT_CSS}</style>',
        f'<clipPath id="split-card-clip"><rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="16"/></clipPath>',
        f'<clipPath id="illus-viewport-clip"><rect x="{card_x}" y="{illus_y}" width="{card_w}" height="{illus_h}"/></clipPath>',
        '</defs>',

        # Canvas + Approved Subtle Diagonal Lavender Plane
        '<rect width="1080" height="1080" fill="#FCFBFF"/>',
        '<polygon points="734,1080 1036,0 1080,0 1080,1080" fill="#F2EAFF" fill-opacity="0.75"/>',

        # Approved Outer Structural Frame & Header/Footer Rules
        '<rect x="48" y="48" width="984" height="984" rx="16" fill="none" stroke="#E2D9FA" stroke-width="1.5"/>',
        '<line x1="48" y1="132" x2="1032" y2="132" stroke="#E2D9FA" stroke-width="1.5"/>',
        '<line x1="48" y1="952" x2="1032" y2="952" stroke="#E2D9FA" stroke-width="1.5"/>',

        # Canonical Byte-Identical AETHRA Logo & Outlined Wordmark
        LOGO,

        # Header Right Pill
        '<rect x="786" y="72" width="214" height="36" rx="18" fill="#F2EDFF" stroke="#E2D9FA" stroke-width="1.2"/>',
        tx('header_tag', COPY['header_tag'], 893, 95, size=13, weight=500, color='violet-deep', rtl=False, anchor='middle', family='IBM Plex Mono', zone=(786, 72, 1000, 108), spacing=1.0),

        # Editorial Arabic Header Copy (RTL, aligned to 992 right margin)
        tx('eyebrow', COPY['eyebrow'], 988, 174, size=21, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(88, 140, 992, 200)),
        tx('title_1', COPY['title_1'], 988, 232, size=52, weight=600, color='ink', rtl=True, anchor='start', zone=(88, 170, 992, 265)),
        tx('title_2', COPY['title_2'], 988, 294, size=52, weight=600, color='ink', rtl=True, anchor='start', zone=(88, 232, 992, 325)),
        tx('support', COPY['support'], 988, 338, size=24, weight=400, color='muted-ink', rtl=True, anchor='start', zone=(88, 304, 992, 360)),

        # Split-Screen Comparison Container
        f'<g clip-path="url(#split-card-clip)">',
        # Top Header Strip inside Split Card (Left muted / Right lavender)
        f'<rect x="{card_x}" y="{card_y}" width="{card_w / 2}" height="{header_h}" fill="#ECEAF2"/>',
        f'<rect x="{mid_x}" y="{card_y}" width="{card_w / 2}" height="{header_h}" fill="#F2EDFF"/>',
        f'<line x1="{card_x}" y1="{illus_y}" x2="{card_x + card_w}" y2="{illus_y}" stroke="#E2D9FA" stroke-width="1.5"/>',

        # Clipped Illustration Viewport
        f'<g clip-path="url(#illus-viewport-clip)">',
        f'<image id="owner-split-illustration" x="{card_x}" y="{placed_y:.2f}" width="{placed_w}" height="{placed_h:.2f}" preserveAspectRatio="xMidYMid meet" href="{data_uri_png(ILLUS)}"/>',
        '</g>',

        # Bottom Micro-Comparison Footer Strip inside Split Card
        f'<rect x="{card_x}" y="{footer_y}" width="{card_w / 2}" height="{footer_h}" fill="#F5F4F8"/>',
        f'<rect x="{mid_x}" y="{footer_y}" width="{card_w / 2}" height="{footer_h}" fill="#FAF8FF"/>',
        f'<line x1="{card_x}" y1="{footer_y}" x2="{card_x + card_w}" y2="{footer_y}" stroke="#E2D9FA" stroke-width="1.5"/>',

        # Center Split Divider Line (from top of card to bottom of card)
        f'<line x1="{mid_x}" y1="{card_y}" x2="{mid_x}" y2="{card_y + card_h}" stroke="#FFFFFF" stroke-width="4"/>',
        f'<line x1="{mid_x}" y1="{card_y}" x2="{mid_x}" y2="{card_y + card_h}" stroke="#B18CFE" stroke-width="1.5"/>',
        '</g>',

        # Outer Border on top of clipped card
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="16" fill="none" stroke="#E2D9FA" stroke-width="1.5"/>',

        # Left Header Labels (AS IS — Without Website / App)
        '<circle cx="514" cy="390" r="5" fill="#8C869C"/>',
        tx('left_label', COPY['left_label'], 498, 397, size=20, weight=600, color='#3F3A4E', rtl=True, anchor='start', zone=(170, 368, 528, 414)),
        tx('left_tag', COPY['left_tag'], 112, 395, size=12, weight=500, color='muted-ink', rtl=False, anchor='start', family='IBM Plex Mono', zone=(96, 368, 170, 414), spacing=1.0),

        # Right Header Labels (TO BE — With Website / App)
        '<circle cx="966" cy="390" r="5" fill="#7446F5"/>',
        tx('right_label', COPY['right_label'], 950, 397, size=20, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(630, 368, 980, 414)),
        tx('right_tag', COPY['right_tag'], 564, 395, size=12, weight=500, color='violet-deep', rtl=False, anchor='start', family='IBM Plex Mono', zone=(548, 368, 628, 414), spacing=1.0),

        # Center Transition Badge (Left -> Right, positioned cleanly in open background above floating UI card)
        '<circle cx="540" cy="488" r="18" fill="#FFFFFF" stroke="#7446F5" stroke-width="1.75"/>',
        '<path d="M533 488 H547 M542 482.5 L547.5 488 L542 493.5" fill="none" stroke="#5D2BE7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
    ]

    # Left Micro-Comparison Pills (3 across in x=104..524, width 420px; RTL order right-to-left)
    pill_w = 132
    pill_h = 42
    pill_y = footer_y + 18  # 868
    left_xs = [392, 248, 104]  # pill 0 on right of left half, pill 1 middle, pill 2 left
    for idx, (px, label) in enumerate(zip(left_xs, COPY['left_pills'])):
        parts.append(f'<rect x="{px}" y="{pill_y}" width="{pill_w}" height="{pill_h}" rx="8" fill="#FFFFFF" stroke="#D8D4E2" stroke-width="1.2"/>')
        parts.append(f'<circle cx="{px + pill_w - 16}" cy="{pill_y + pill_h / 2}" r="3.5" fill="#8C869C"/>')
        parts.append(tx(f'left_pill_{idx}', label, px + pill_w / 2 - 5, pill_y + 27, size=18, weight=600, color='#464156', rtl=True, anchor='middle', zone=(px + 6, pill_y + 2, px + pill_w - 6, pill_y + pill_h - 2)))

    # Right Micro-Comparison Pills (3 across in x=556..976, width 420px; RTL order right-to-left)
    right_xs = [844, 700, 556]
    for idx, (px, label) in enumerate(zip(right_xs, COPY['right_pills'])):
        parts.append(f'<rect x="{px}" y="{pill_y}" width="{pill_w}" height="{pill_h}" rx="8" fill="#F2EDFF" stroke="#B18CFE" stroke-width="1.2"/>')
        parts.append(f'<circle cx="{px + pill_w - 16}" cy="{pill_y + pill_h / 2}" r="3.5" fill="#7446F5"/>')
        parts.append(tx(f'right_pill_{idx}', label, px + pill_w / 2 - 5, pill_y + 27, size=18, weight=600, color='ink', rtl=True, anchor='middle', zone=(px + 6, pill_y + 2, px + pill_w - 6, pill_y + pill_h - 2)))

    # Approved Footer Strip
    parts += [
        tx('footer_brand', COPY['footer_brand'], 80, 996, size=14, weight=500, color='ink', rtl=False, anchor='start', family='IBM Plex Mono', zone=(72, 958, 250, 1024), spacing=1.5),
        tx('footer_tagline', COPY['footer_tagline'], 540, 996, size=12, weight=500, color='muted-ink', rtl=False, anchor='middle', family='IBM Plex Mono', zone=(250, 958, 830, 1024), spacing=0.8),
        tx('footer_services', COPY['footer_services'], 1000, 996, size=12, weight=500, color='violet-deep', rtl=False, anchor='end', family='IBM Plex Mono', zone=(800, 958, 1008, 1024), spacing=0.8),
        '</svg>',
    ]

    svg_path = HERE / 'aethra_digital_presence_as_is_to_be.svg'
    svg_path.write_text('\n'.join(parts), encoding='utf-8')
    print(f'Wrote {svg_path}')


if __name__ == '__main__':
    build()
