"""Build V2 refined 1080x1080 editable AETHRA carousel SVGs from approved brand masters."""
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

C = {k: v['value'] for k, v in json.loads(TOKENS.read_text(encoding='utf-8'))['color'].items()}
COPY = json.loads((HERE / 'content.ar.json').read_text(encoding='utf-8'))['slides']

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
LOGO_LIGHT = '<g id="aethra-original-header" data-origin="approved-template">' + ''.join(logo_groups) + '</g>'
LOGO_DARK = '<g id="aethra-original-header-dark" data-origin="approved-template">' + logo_groups[0] + logo_groups[1].replace('#171327', '#FCFBFF') + '</g>'
SYMBOL_PATH = re.search(r'<path d="([^"]+)"', logo_groups[0]).group(1)

SHARED_DEFS = (
    '<filter id="aethra-card-shadow" x="-8%" y="-8%" width="116%" height="122%">'
    '<feDropShadow dx="0" dy="8" stdDeviation="12" flood-color="#171327" flood-opacity="0.055"/>'
    '</filter>'
    '<filter id="aethra-violet-shadow" x="-10%" y="-10%" width="120%" height="126%">'
    '<feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#5D2BE7" flood-opacity="0.10"/>'
    '</filter>'
    '<linearGradient id="aethra-cta-grad" x1="0%" y1="0%" x2="100%" y2="100%">'
    '<stop offset="0%" stop-color="#7C4FFF"/><stop offset="100%" stop-color="#5D2BE7"/>'
    '</linearGradient>'
    '<linearGradient id="aethra-split-seam" x1="0%" y1="0%" x2="0%" y2="100%">'
    '<stop offset="0%" stop-color="#D5C6FA" stop-opacity="0.25"/>'
    '<stop offset="50%" stop-color="#7446F5" stop-opacity="0.85"/>'
    '<stop offset="100%" stop-color="#D5C6FA" stop-opacity="0.25"/>'
    '</linearGradient>'
)


def esc(s):
    return html.escape(str(s), quote=True)


def uri(p: Path) -> str:
    return 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode()


def tx(key, value, x, y, size=24, weight=400, color='ink', rtl=True, anchor=None, family=None, zone=(64, 56, 1016, 1024), spacing=0, latin_accent='#B18CFE'):
    family = family or ('IBM Plex Sans Arabic' if rtl else 'IBM Plex Mono')
    anchor = anchor or ('start' if rtl else 'end')
    direction = 'rtl' if rtl else 'ltr'
    fill = C.get(color, color)
    parts = re.split(r'(AETHRA)', str(value))
    spans = []
    for p in parts:
        if p == 'AETHRA' and rtl:
            spans.append(f'<tspan font-family="Space Grotesk" font-weight="600" fill="{latin_accent}" direction="ltr" unicode-bidi="isolate">AETHRA</tspan>')
        else:
            spans.append(esc(p))
    return (
        f'<text data-copy-key="{esc(key)}" data-zone="{",".join(map(str, zone))}" '
        f'x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" direction="{direction}" '
        f'style="unicode-bidi:plaintext" letter-spacing="{spacing}">{"".join(spans)}</text>'
    )


def header_pill(label, dark=False):
    fill = C['ink-elevated'] if dark else C['lavender-tint']
    stroke = C['ink-border'] if dark else '#DDD2FA'
    tcolor = C['violet-soft'] if dark else C['violet-deep']
    return (
        f'<rect x="824" y="72" width="176" height="36" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
        + tx('header_tag', label, 912, 96, size=15, weight=600, color=tcolor, rtl=True, anchor='middle', zone=(824, 70, 1000, 110))
    )


def progress_dots(active_idx, dark=False):
    # Subtle RTL-friendly carousel indicator aligned with visual progression
    dots = []
    start_x = 500
    for i in range(5):
        cx = start_x + i * 20
        is_active = (i + 1) == active_idx
        if is_active:
            dots.append(f'<rect x="{cx - 10}" y="987" width="22" height="7" rx="3.5" fill="{C["violet-soft"] if dark else C["violet-primary"]}"/>')
            start_x += 12
        else:
            dots.append(f'<circle cx="{cx}" cy="990.5" r="3.2" fill="{C["ink-border"] if dark else "#D8CEF2"}"/>')
    return ''.join(dots)


def shell(slide_idx, title_str, header_label, dark=False, extra_defs=''):
    bg = C['ink'] if dark else C['surface']
    plane = C['ink-elevated'] if dark else '#F2EAFF'
    plane_op = '0.85' if dark else '0.72'
    border = C['ink-border'] if dark else C['lavender-border']
    logo = LOGO_DARK if dark else LOGO_LIGHT
    brand_color = C['surface'] if dark else C['ink']
    page_color = C['violet-soft'] if dark else C['muted-ink']
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080" lang="ar">',
        f'<title>{esc(title_str)}</title>',
        '<defs>',
        gradient,
        SHARED_DEFS,
        f'<style>{FONT_CSS}</style>',
        extra_defs,
        '</defs>',
        f'<rect width="1080" height="1080" fill="{bg}"/>',
        f'<polygon points="734,1080 1036,0 1080,0 1080,1080" fill="{plane}" fill-opacity="{plane_op}"/>',
        f'<rect x="48" y="48" width="984" height="984" rx="16" fill="none" stroke="{border}" stroke-width="1.5"/>',
        f'<line x1="48" y1="132" x2="1032" y2="132" stroke="{border}" stroke-width="1.5"/>',
        f'<line x1="48" y1="952" x2="1032" y2="952" stroke="{border}" stroke-width="1.5"/>',
        logo,
        header_pill(header_label, dark=dark),
        tx('footer_brand', 'AETHRA', 80, 996, size=14, weight=500, color=brand_color, rtl=False, anchor='start', family='IBM Plex Mono', zone=(72, 958, 250, 1024), spacing=1.5),
        progress_dots(slide_idx, dark=dark),
        tx('footer_page', f'{slide_idx:02d} / 05', 1000, 996, size=14, weight=500, color=page_color, rtl=False, anchor='end', family='IBM Plex Mono', zone=(850, 958, 1008, 1024), spacing=0.5),
    ]


def icon_svg(kind, cx, cy, color='#5D2BE7', scale=1.0):
    if kind == 'search':
        g = f'<circle cx="-2.5" cy="-2.5" r="9.5" fill="none" stroke="{color}" stroke-width="2.2"/><line x1="4.5" y1="4.5" x2="11.5" y2="11.5" stroke="{color}" stroke-width="2.4" stroke-linecap="round"/>'
    elif kind == 'tap':
        g = f'<rect x="-9" y="-12.5" width="18" height="25" rx="4" fill="none" stroke="{color}" stroke-width="2.1"/><line x1="-3.5" y1="7" x2="3.5" y2="7" stroke="{color}" stroke-width="2.1" stroke-linecap="round"/><circle cx="0" cy="-3" r="2.6" fill="{color}"/>'
    elif kind == 'shield':
        g = f'<path d="M0 -12.5 L10.5 -7.8 V1 C10.5 7.5 5.8 11.5 0 13.5 C-5.8 11.5 -10.5 7.5 -10.5 1 V-7.8 Z" fill="none" stroke="{color}" stroke-width="2.1" stroke-linejoin="round"/><path d="M-4.2 1 L-1 4.2 L5.2 -2.2" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'growth':
        g = f'<path d="M-11.5 8.5 L-3.5 0.5 L2 4.5 L11.5 -6.5" fill="none" stroke="{color}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/><path d="M5.5 -6.5 H11.5 V-0.5" fill="none" stroke="{color}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'check':
        g = f'<path d="M-5.5 0.2 L-1.5 4.2 L6 -4.2" fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'alert':
        g = f'<line x1="0" y1="-5" x2="0" y2="1.5" stroke="{color}" stroke-width="2.3" stroke-linecap="round"/><circle cx="0" cy="5.5" r="1.4" fill="{color}"/>'
    elif kind == 'bell':
        g = f'<path d="M0 -10.5 C-5.2 -10.5 -7.5 -6.8 -7.5 -1 V4 L-10.5 7 H10.5 L7.5 4 V-1 C7.5 -6.8 5.2 -10.5 0 -10.5 Z" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/><path d="M-2.8 9.8 C-1.8 11.6 1.8 11.6 2.8 9.8" fill="none" stroke="{color}" stroke-width="2.1" stroke-linecap="round"/>'
    elif kind == 'bookmark':
        g = f'<path d="M-5.5 -8.5 H5.5 V9.5 L0 4.8 L-5.5 9.5 Z" fill="none" stroke="{color}" stroke-width="2.0" stroke-linejoin="round"/>'
    else:
        g = ''
    return f'<g transform="translate({cx},{cy}) scale({scale})">{g}</g>'


# ==============================================================================
# SLIDE 1 — HOOK (Refined split composition, unified left-swipe directional logic)
# ==============================================================================
def build_slide_1():
    d = COPY['slide_01_hook']
    illus = OUT / 'assets' / 'slide1_split.png'
    with Image.open(illus) as im:
        iw, ih = im.size
    card_x, card_y, card_w, card_h = 88, 344, 904, 502
    placed_h = card_w * ih / iw

    s = shell(1, 'AETHRA — Slide 01 Hook (V2)', d['header_tag'], dark=False, extra_defs=f'<clipPath id="s1-clip"><rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="20"/></clipPath>')
    s += [
        tx('title_1', d['title_1'], 988, 204, size=52, weight=600, color='ink', rtl=True, anchor='start', zone=(88, 140, 992, 236)),
        tx('title_2', d['title_2'], 988, 266, size=52, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(88, 204, 992, 296)),
        tx('subtitle', d['subtitle'], 988, 316, size=24, weight=400, color='muted-ink', rtl=True, anchor='start', zone=(88, 282, 992, 340)),

        # Elevated Split-Screen Card with refined architectural split seam (no conflicting central arrow)
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="20" fill="#FFFFFF" filter="url(#aethra-card-shadow)"/>',
        '<g clip-path="url(#s1-clip)">',
        f'<image id="s1-split" x="{card_x}" y="{card_y}" width="{card_w}" height="{placed_h:.2f}" preserveAspectRatio="xMidYMid meet" href="{uri(illus)}"/>',
        # Soft dark framing veil on left edge vs crisp lavender sheen on right border to heighten contrast gently
        f'<rect x="{card_x}" y="{card_y}" width="{card_w / 2}" height="58" fill="#171327" fill-opacity="0.10"/>',
        f'<rect x="540" y="{card_y}" width="{card_w / 2}" height="58" fill="#7446F5" fill-opacity="0.05"/>',
        # Crisp architectural vertical seam (replaces conflicting right-arrow)
        f'<line x1="540" y1="{card_y}" x2="540" y2="{card_y + card_h}" stroke="#FFFFFF" stroke-width="5"/>',
        f'<line x1="540" y1="{card_y}" x2="540" y2="{card_y + card_h}" stroke="url(#aethra-split-seam)" stroke-width="2"/>',
        '</g>',
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="20" fill="none" stroke="#DDD2FA" stroke-width="1.5"/>',

        # Refined top badges inside each half (balanced pill geometry)
        '<rect x="112" y="366" width="206" height="36" rx="18" fill="#231F31" fill-opacity="0.86"/>',
        '<circle cx="298" cy="384" r="4" fill="#D97360"/>',
        tx('left_badge', d['left_badge'], 198, 390, size=16, weight=600, color='#FCFBFF', rtl=True, anchor='middle', zone=(118, 364, 290, 404)),

        '<rect x="780" y="366" width="188" height="36" rx="18" fill="#7446F5"/>',
        '<circle cx="948" cy="384" r="4" fill="#FFFFFF"/>',
        tx('right_badge', d['right_badge'], 858, 390, size=16, weight=600, color='#FFFFFF', rtl=True, anchor='middle', zone=(784, 364, 940, 404)),

        # Integrated, unambiguous Instagram left-swipe prompt
        '<rect x="358" y="874" width="364" height="48" rx="24" fill="#F4F0FF" stroke="#C7B3FA" stroke-width="1.3" filter="url(#aethra-card-shadow)"/>',
        tx('swipe_cta', d['swipe_cta'], 562, 905, size=20, weight=600, color='violet-deep', rtl=True, anchor='middle', zone=(410, 874, 710, 922)),
        '<path d="M416 898 H392 M399 891 L392 898 L399 905" fill="none" stroke="#5D2BE7" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>',
        '</svg>',
    ]
    (HERE / 'slide_01_hook.svg').write_text('\n'.join(s), encoding='utf-8')


# ==============================================================================
# SLIDE 2 — THE PAIN (Cleaner luxury list rows, subtler warning chips, unboxed numbers)
# ==============================================================================
def build_slide_2():
    d = COPY['slide_02_pain']
    illus = OUT / 'assets' / 'slide2_pain.png'
    with Image.open(illus) as im:
        iw, ih = im.size
    vx, vy, vw, vh = 88, 168, 444, 668
    img_h = vw * ih / iw  # 444 * 1200 / 896 = 594.64 exact 3:4

    s = shell(2, 'AETHRA — Slide 02 Pain (V2)', d['header_tag'], dark=False, extra_defs=f'<clipPath id="s2-clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20"/></clipPath>')
    s += [
        f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20" fill="#ECEAEF" filter="url(#aethra-card-shadow)"/>',
        '<g clip-path="url(#s2-clip)">',
        f'<image id="s2-pain" x="{vx}" y="{vy}" width="{vw}" height="{img_h:.2f}" preserveAspectRatio="xMidYMid meet" href="{uri(illus)}"/>',
        f'<rect x="{vx}" y="{vy + img_h:.0f}" width="{vw}" height="{vh - img_h:.0f}" fill="#F3F2F6"/>',
        f'<line x1="{vx}" y1="{vy + img_h:.0f}" x2="{vx + vw}" y2="{vy + img_h:.0f}" stroke="#DFDCE6" stroke-width="1.2"/>',
        f'<circle cx="{vx + vw - 30}" cy="{vy + img_h + (vh - img_h) / 2:.0f}" r="4.5" fill="#C96452"/>',
        tx('visual_caption', d['visual_caption'], vx + vw - 46, int(vy + img_h + 43), size=18, weight=600, color='#464156', rtl=True, anchor='start', zone=(vx + 16, int(vy + img_h + 8), vx + vw - 40, vy + vh - 8)),
        '</g>',
        f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20" fill="none" stroke="#DCD8E4" stroke-width="1.4"/>',

        # Right column editorial header
        tx('eyebrow', d['eyebrow'], 990, 196, size=20, weight=600, color='muted-ink', rtl=True, anchor='start', zone=(554, 166, 992, 218)),
        tx('title_1', d['title_1'], 990, 252, size=46, weight=600, color='ink', rtl=True, anchor='start', zone=(554, 198, 992, 284)),
        tx('title_2', d['title_2'], 990, 310, size=42, weight=600, color='ink', rtl=True, anchor='start', zone=(554, 258, 992, 342)),
    ]

    # Refined de-boxed editorial pain rows (clean unboxed mono numbers + subtle right accent strip + soft coral dot)
    row_x, row_w, row_h, gap = 560, 432, 76, 18
    for idx, label in enumerate(d['points']):
        ry = 368 + idx * (row_h + gap)
        s.append(f'<rect x="{row_x}" y="{ry}" width="{row_w}" height="{row_h}" rx="14" fill="#FFFFFF" stroke="#E2DFEA" stroke-width="1.3" filter="url(#aethra-card-shadow)"/>')
        # Subtle right-edge status indicator bar
        s.append(f'<rect x="{row_x + row_w - 6}" y="{ry + 18}" width="3" height="40" rx="1.5" fill="#D58677" fill-opacity="0.75"/>')
        # Soft muted alert badge
        s.append(f'<circle cx="{row_x + row_w - 36}" cy="{ry + row_h / 2}" r="14" fill="#F9F1F0" stroke="#ECD4D0" stroke-width="1"/>')
        s.append(icon_svg('alert', row_x + row_w - 36, ry + row_h / 2, color='#C46252', scale=0.92))
        # Pain phrase
        s.append(tx(f'point_{idx}', label, row_x + row_w - 64, ry + 47, size=26, weight=600, color='ink', rtl=True, anchor='start', zone=(row_x + 72, ry + 8, row_x + row_w - 58, ry + row_h - 6)))
        # Clean unboxed editorial index numeral
        s.append(tx(f'num_{idx}', f'{idx + 1:02d}', row_x + 28, ry + 43, size=14, weight=500, color='#9690A6', rtl=False, anchor='start', family='IBM Plex Mono', zone=(row_x + 16, ry + 18, row_x + 68, ry + 58)))

    # Refined lightweight takeaway strip
    s += [
        '<rect x="88" y="868" width="904" height="56" rx="14" fill="#F5F4F8" stroke="#E2DFEA" stroke-width="1.2"/>',
        tx('closing', d['closing'], 540, 904, size=21, weight=600, color='#464156', rtl=True, anchor='middle', zone=(108, 870, 972, 922)),
        '</svg>',
    ]
    (HERE / 'slide_02_pain.svg').write_text('\n'.join(s), encoding='utf-8')


# ==============================================================================
# SLIDE 3 — THE DIFFERENCE (Mirrors Slide 2 rhythm with elevated violet clarity)
# ==============================================================================
def build_slide_3():
    d = COPY['slide_03_solution']
    illus = OUT / 'assets' / 'slide3_organized.png'
    with Image.open(illus) as im:
        iw, ih = im.size
    vx, vy, vw, vh = 88, 168, 444, 668
    img_h = vw * ih / iw

    s = shell(3, 'AETHRA — Slide 03 Solution (V2)', d['header_tag'], dark=False, extra_defs=f'<clipPath id="s3-clip"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20"/></clipPath>')
    s += [
        f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20" fill="#FCFBFF" filter="url(#aethra-violet-shadow)"/>',
        '<g clip-path="url(#s3-clip)">',
        f'<image id="s3-organized" x="{vx}" y="{vy}" width="{vw}" height="{img_h:.2f}" preserveAspectRatio="xMidYMid meet" href="{uri(illus)}"/>',
        f'<rect x="{vx}" y="{vy + img_h:.0f}" width="{vw}" height="{vh - img_h:.0f}" fill="#F4F0FF"/>',
        f'<line x1="{vx}" y1="{vy + img_h:.0f}" x2="{vx + vw}" y2="{vy + img_h:.0f}" stroke="#DDD2FA" stroke-width="1.2"/>',
        f'<circle cx="{vx + vw - 30}" cy="{vy + img_h + (vh - img_h) / 2:.0f}" r="4.5" fill="#7446F5"/>',
        tx('visual_caption', d['visual_caption'], vx + vw - 46, int(vy + img_h + 43), size=18, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(vx + 16, int(vy + img_h + 8), vx + vw - 40, vy + vh - 8)),
        '</g>',
        f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="20" fill="none" stroke="#D2C2FA" stroke-width="1.5"/>',

        # Right column editorial header
        tx('eyebrow', d['eyebrow'], 990, 196, size=20, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(554, 166, 992, 218)),
        tx('title_1', d['title_1'], 990, 252, size=46, weight=600, color='ink', rtl=True, anchor='start', zone=(554, 198, 992, 284)),
        tx('title_2', d['title_2'], 990, 310, size=42, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(554, 258, 992, 342)),
    ]

    # Refined checklist UI (consistent with Slide 2, progressive positive emphasis)
    row_x, row_w, row_h, gap = 560, 432, 76, 18
    for idx, label in enumerate(d['points']):
        ry = 368 + idx * (row_h + gap)
        is_hero = idx == 0
        fill = '#F4F0FF' if is_hero else '#FFFFFF'
        stroke = '#8B65F7' if is_hero else '#DFD6FA'
        s.append(f'<rect x="{row_x}" y="{ry}" width="{row_w}" height="{row_h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="{1.5 if is_hero else 1.3}" filter="url(#aethra-card-shadow)"/>')
        # Subtle violet right accent bar on hero row
        if is_hero:
            s.append(f'<rect x="{row_x + row_w - 6}" y="{ry + 18}" width="3.5" height="40" rx="1.75" fill="#7446F5"/>')
        # Refined check circle: solid violet on hero, soft lavender tint with violet stroke on others for luxury restraint
        circle_fill = '#7446F5' if is_hero else '#F2EDFF'
        circle_stroke = '#7446F5' if is_hero else '#CBB8FA'
        check_col = '#FFFFFF' if is_hero else '#5D2BE7'
        s.append(f'<circle cx="{row_x + row_w - 36}" cy="{ry + row_h / 2}" r="14.5" fill="{circle_fill}" stroke="{circle_stroke}" stroke-width="1.2"/>')
        s.append(icon_svg('check', row_x + row_w - 36, ry + row_h / 2, color=check_col, scale=0.95))
        # Benefit phrase
        s.append(tx(f'point_{idx}', label, row_x + row_w - 64, ry + 47, size=26, weight=600, color='ink', rtl=True, anchor='start', zone=(row_x + 72, ry + 8, row_x + row_w - 58, ry + row_h - 6)))
        # Clean unboxed violet index numeral
        s.append(tx(f'num_{idx}', f'{idx + 1:02d}', row_x + 28, ry + 43, size=14, weight=500, color='violet-deep', rtl=False, anchor='start', family='IBM Plex Mono', zone=(row_x + 16, ry + 18, row_x + 68, ry + 58)))

    # Elevated lavender takeaway strip
    s += [
        '<rect x="88" y="868" width="904" height="56" rx="14" fill="#F2EDFF" stroke="#C5B2FA" stroke-width="1.3"/>',
        tx('closing', d['closing'], 540, 904, size=21, weight=600, color='violet-deep', rtl=True, anchor='middle', zone=(108, 870, 972, 922)),
        '</svg>',
    ]
    (HERE / 'slide_03_solution.svg').write_text('\n'.join(s), encoding='utf-8')


# ==============================================================================
# SLIDE 4 — VALUE / WHY IT MATTERS (Major UI Polish: Coherent Flow Bar + Luxury 2x2 Grid)
# ==============================================================================
def build_slide_4():
    d = COPY['slide_04_value']
    s = shell(4, 'AETHRA — Slide 04 Business Value (V2)', d['header_tag'], dark=False)
    s += [
        tx('eyebrow', d['eyebrow'], 988, 176, size=20, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(88, 146, 992, 198)),
        tx('title_1', d['title_1'], 988, 234, size=48, weight=600, color='ink', rtl=True, anchor='start', zone=(88, 178, 992, 264)),
        tx('title_2', d['title_2'], 988, 292, size=48, weight=600, color='violet-deep', rtl=True, anchor='start', zone=(88, 236, 992, 322)),

        # Coherent 4-Step Connected Stepper Strip (integrated horizontal flow bar)
        '<rect x="88" y="328" width="904" height="114" rx="18" fill="#FFFFFF" stroke="#DFD6FA" stroke-width="1.4" filter="url(#aethra-card-shadow)"/>',
        # Soft highlight pod behind final destination step (leftmost in RTL flow: x=104..288)
        '<rect x="104" y="338" width="184" height="94" rx="13" fill="#F4F0FF" stroke="#D5C6FA" stroke-width="1.1"/>',
    ]

    flow_icons = ['search', 'tap', 'shield', 'growth']
    # Centers RTL: right to left -> 880, 653, 427, 196
    flow_xs = [880, 653, 427, 196]
    for i, (cx, label, ikind) in enumerate(zip(flow_xs, d['flow'], flow_icons)):
        is_last = (i == 3)
        sq_fill = '#7446F5' if is_last else '#F5F1FF'
        sq_stroke = '#7446F5' if is_last else '#DED3FC'
        icon_col = '#FFFFFF' if is_last else '#5D2BE7'
        # Rounded-square icon chip (replaces plain circle for sharper AETHRA geometry)
        s.append(f'<rect x="{cx - 21}" y="348" width="42" height="42" rx="12" fill="{sq_fill}" stroke="{sq_stroke}" stroke-width="1.2"/>')
        s.append(icon_svg(ikind, cx, 369, color=icon_col, scale=0.92))
        s.append(tx(f'flow_{i}', label, cx, 417, size=18, weight=600, color='violet-deep' if is_last else 'ink', rtl=True, anchor='middle', zone=(cx - 95, 392, cx + 95, 438)))
        if i < 3:
            nx = flow_xs[i + 1]
            # Crisp solid connector rail + sleek directional chevron outside highlight pod border
            x1 = cx - 42
            x2 = 298 if i == 2 else (nx + 42)
            mx = (x1 + x2) / 2
            s.append(f'<line x1="{x1}" y1="369" x2="{x2}" y2="369" stroke="#DDD2FA" stroke-width="1.8" stroke-linecap="round"/>')
            s.append(f'<circle cx="{mx:.1f}" cy="369" r="11" fill="#FCFBFF" stroke="#DDD2FA" stroke-width="1.1"/>')
            s.append(f'<path d="M{mx + 2.5:.1f} 364.5 L{mx - 2.5:.1f} 369 L{mx + 2.5:.1f} 373.5" fill="none" stroke="#7446F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')

    # 2x2 Luxury Editorial Value Cards (balanced internal rhythm, unboxed numerals, rounded-square icon chips)
    card_positions = [
        (552, 468),  # 01 top-right
        (88, 468),   # 02 top-left
        (552, 700),  # 03 bottom-right
        (88, 700),   # 04 bottom-left
    ]
    card_icons = ['search', 'tap', 'shield', 'growth']
    cw, ch = 440, 214
    for idx, ((cx, cy), card, ikind) in enumerate(zip(card_positions, d['cards'], card_icons)):
        is_hero = (idx == 0)
        is_final = (idx == 3)
        fill = '#F4F0FF' if is_hero else '#FFFFFF'
        stroke = '#8B65F7' if is_hero else '#E1D9F9'
        sw = 1.5 if is_hero else 1.3
        shadow = 'url(#aethra-violet-shadow)' if is_hero else 'url(#aethra-card-shadow)'

        s.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" filter="{shadow}"/>')
        if is_final:
            # Subtle AETHRA geometric corner plane accent on final growth card
            s.append(f'<path d="M{cx + 110} {cy + ch} L{cx + 160} {cy + ch - 46} H{cx + cw - 18} Q{cx + cw} {cy + ch - 46} {cx + cw} {cy + ch - 28} V{cy + ch - 18} Q{cx + cw} {cy + ch} {cx + cw - 18} {cy + ch} Z" fill="#F6F2FF" fill-opacity="0.7"/>')

        # Rounded-square custom icon container top-right
        ic_fill = '#7446F5' if is_hero else '#F3EEFF'
        ic_stroke = '#7446F5' if is_hero else '#DCD0FC'
        ic_col = '#FFFFFF' if is_hero else '#5D2BE7'
        s.append(f'<rect x="{cx + cw - 74}" y="{cy + 26}" width="46" height="46" rx="13" fill="{ic_fill}" stroke="{ic_stroke}" stroke-width="1.2"/>')
        s.append(icon_svg(ikind, cx + cw - 51, cy + 49, color=ic_col, scale=1.0))

        # Unboxed editorial numeral + subtle architectural hairline top-left
        s.append(tx(f'card_num_{idx}', card['num'], cx + 30, cy + 54, size=15, weight=500, color='violet-deep' if is_hero else '#8F87A3', rtl=False, anchor='start', family='IBM Plex Mono', zone=(cx + 22, cy + 24, cx + 80, cy + 68)))

        # Crisp hairline divider separating header icon row from editorial copy
        s.append(f'<line x1="{cx + 28}" y1="{cy + 88}" x2="{cx + cw - 28}" y2="{cy + 88}" stroke="#{"DFD3FC" if is_hero else "EEEAF9"}" stroke-width="1.1"/>')

        # Tighter, better-balanced title & concise body
        s.append(tx(f'card_title_{idx}', card['title'], cx + cw - 28, cy + 132, size=29, weight=600, color='ink', rtl=True, anchor='start', zone=(cx + 22, cy + 94, cx + cw - 20, cy + 154)))
        s.append(tx(f'card_body_{idx}', card['body'], cx + cw - 28, cy + 176, size=21, weight=400, color='muted-ink', rtl=True, anchor='start', zone=(cx + 22, cy + 144, cx + cw - 20, cy + 202)))

    s.append('</svg>')
    (HERE / 'slide_04_value.svg').write_text('\n'.join(s), encoding='utf-8')


# ==============================================================================
# SLIDE 5 — CTA / FOLLOW REMINDER (Refined Dark Luxury Closing Slide)
# ==============================================================================
def build_slide_5():
    d = COPY['slide_05_cta']
    s = shell(5, 'AETHRA — Slide 05 CTA Follow (V2)', d['header_tag'], dark=True)
    s += [
        # Dual-layered luxury monogram emblem frame
        '<rect x="462" y="196" width="156" height="156" rx="28" fill="#1E1832" stroke="#3D335E" stroke-width="1.4" filter="url(#aethra-violet-shadow)"/>',
        '<rect x="472" y="206" width="136" height="136" rx="22" fill="#241E3C" stroke="#31294E" stroke-width="1"/>',
        f'<g transform="translate(490,224) scale(0.10)"><path d="{SYMBOL_PATH}" fill="url(#aethra-violet-grad)" fill-rule="evenodd"/></g>',

        # Main CTA Headline with refined hierarchy
        tx('title_1', d['title_1'], 540, 428, size=46, weight=600, color='#FCFBFF', rtl=True, anchor='middle', zone=(88, 372, 992, 458)),
        tx('title_2', d['title_2'], 540, 502, size=56, weight=600, color='#FCFBFF', rtl=True, anchor='middle', zone=(88, 442, 992, 536), latin_accent='#B18CFE'),
        tx('subtitle', d['subtitle'], 540, 562, size=25, weight=400, color='#C6BFDA', rtl=True, anchor='middle', zone=(88, 526, 992, 598)),

        # Gradient Follow Button with crisp inner edge & balanced icon/label pairing
        '<rect x="295" y="624" width="490" height="84" rx="16" fill="url(#aethra-cta-grad)" stroke="#9C7AF9" stroke-width="1.1" filter="url(#aethra-violet-shadow)"/>',
        icon_svg('bell', 642, 666, color='#FFFFFF', scale=1.22),
        tx('cta_button', d['cta_button'], 520, 677, size=28, weight=600, color='#FFFFFF', rtl=True, anchor='middle', zone=(315, 630, 622, 704)),

        # Sleek Secondary Save & Share Reminder Strip (compact & optically balanced)
        '<rect x="242" y="756" width="596" height="52" rx="26" fill="#1F1933" stroke="#393058" stroke-width="1.2"/>',
        icon_svg('bookmark', 784, 782, color='#B18CFE', scale=0.98),
        tx('save_note', d['save_note'], 526, 790, size=20, weight=400, color='#D4CEE6', rtl=True, anchor='middle', zone=(254, 758, 766, 808)),
        '</svg>',
    ]
    (HERE / 'slide_05_cta.svg').write_text('\n'.join(s), encoding='utf-8')


if __name__ == '__main__':
    build_slide_1()
    build_slide_2()
    build_slide_3()
    build_slide_4()
    build_slide_5()
    print('Built 5 V2 refined editable 1080x1080 carousel SVGs.')
