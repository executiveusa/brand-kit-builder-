"""Check a built launch kit and write kit-check.md beside it.

    python3 check_kit.py KIT_DIR brand.json

Fails when:
  - any master logo SVG (NN_logo-*/svg/*.svg) holds anything but filled vector shapes:
    an <image>, <text>, <use>, <foreignObject>, an embedded data: URI, or a stroke;
  - a required file is missing (every lockup in every colour variant as SVG, PDF and PNG at
    each png_widths, plus icons, colour, type, social and ad files), or a PNG is the wrong size;
  - brand.json does not say whether the logo is original vector artwork or a redraw of a raster;
  - a contrast pair in brand.json is below 4.5:1;
  - a typeface in brand.json has no licence or no source.
The first line of kit-check.md is `pass`, `hold: <reason>` (files pass, logo not yet approved) or `fail: <reasons>`. Exit code 0 for pass or hold, 1 for fail.
Standard library plus Pillow.
"""
import glob, json, os, re, subprocess, sys, datetime
import xml.etree.ElementTree as ET
from PIL import Image

if len(sys.argv) != 3:
    sys.exit(__doc__)
KIT, BRAND = sys.argv[1], sys.argv[2]
cfg = json.load(open(BRAND, encoding='utf-8'))
slug = cfg['slug']
fails, notes = [], []

# 1. vector master
ALLOWED = {'svg', 'g', 'path', 'title', 'desc', 'defs', 'clipPath', 'rect', 'circle', 'ellipse', 'polygon'}
masters = sorted(glob.glob(os.path.join(KIT, '0*_logo-*', 'svg', '*.svg')))
if not masters:
    fails.append('no master logo SVGs found')
for f in masters:
    text = open(f, encoding='utf-8').read()
    if 'data:' in text:
        fails.append(f'{os.path.relpath(f, KIT)}: embedded data URI')
    for el in ET.fromstring(text).iter():
        tag = el.tag.split('}')[-1]
        if tag not in ALLOWED:
            fails.append(f'{os.path.relpath(f, KIT)}: <{tag}> is not a filled vector shape')
        stroke = el.get('stroke') or ''
        if (stroke and stroke != 'none') or 'stroke:' in (el.get('style') or ''):
            fails.append(f'{os.path.relpath(f, KIT)}: stroke on <{tag}>')
notes.append(f'{len(masters)} master SVGs checked')

# 2. required files and sizes
REQUIRED = {
    '05_favicon-app-icons/favicon.ico': None, '05_favicon-app-icons/favicon.svg': None,
    '05_favicon-app-icons/apple-touch-icon.png': (180, 180), '05_favicon-app-icons/android-chrome-192x192.png': (192, 192),
    '05_favicon-app-icons/android-chrome-512x512.png': (512, 512), '05_favicon-app-icons/maskable-icon-512x512.png': (512, 512),
    '05_favicon-app-icons/app-icon-1024x1024.png': (1024, 1024),
    '05_favicon-app-icons/favicon-16x16.png': (16, 16), '05_favicon-app-icons/favicon-32x32.png': (32, 32), '05_favicon-app-icons/favicon-48x48.png': (48, 48),
    '05_favicon-app-icons/site.webmanifest': None, '05_favicon-app-icons/head-snippet.html': None,
    f'06_colour/{slug}-colours.css': None, f'06_colour/{slug}-colours.json': None, f'06_colour/{slug}-colours.ase': None,
    '07_typography/fonts.json': None,
    '08_social/og-image-1200x630.png': (1200, 630), '08_social/social-avatar-400x400.png': (400, 400), '08_social/social-avatar-800x800.png': (800, 800),
    '09_meta-ads/meta-square-1080x1080.png': (1080, 1080), '09_meta-ads/meta-portrait-1440x1800.png': (1440, 1800),
    '09_meta-ads/meta-story-1080x1920.png': (1080, 1920),
    '10_google-ads/google-landscape-1200x628.png': (1200, 628), '10_google-ads/google-square-1200x1200.png': (1200, 1200),
    '10_google-ads/google-portrait-900x1600.png': (900, 1600), '10_google-ads/google-logo-1200x1200.png': (1200, 1200),
    '10_google-ads/google-logo-1200x300.png': (1200, 300),
    f'{slug}-brand-guide.pdf': None, 'CONTACT-SHEET.png': None, 'brand-kit.manifest.json': None,
}
for lk in ('primary', 'wordmark', 'icon'):
    if lk not in cfg['lockups']:
        fails.append(f'brand.json has no "{lk}" lockup')
for vn in ('fullcolor-on-light', 'fullcolor-on-dark', 'black', 'white'):
    if vn not in cfg['variants']:
        fails.append(f'brand.json has no "{vn}" colour variant')
LOGO_DIRS = {'primary': '01_logo-primary', 'wordmark': '02_logo-wordmark', 'icon': '03_logo-icon', 'horizontal': '04_logo-horizontal'}
for lk in cfg['lockups']:
    d = LOGO_DIRS.get(lk, lk)
    for vn in cfg['variants']:
        base = f'{slug}-{lk}-{vn}'
        REQUIRED[f'{d}/svg/{base}.svg'] = None
        REQUIRED[f'{d}/pdf/{base}.pdf'] = None
        for pw in cfg.get('png_widths', [512, 1024, 2048, 4096]):
            REQUIRED[f'{d}/png/{base}-{pw}w.png'] = ('width', pw)
for rel, size in REQUIRED.items():
    p = os.path.join(KIT, rel)
    if not os.path.exists(p):
        fails.append(f'missing {rel}')
    elif size and size[0] == 'width':
        if Image.open(p).size[0] != size[1]:
            fails.append(f'{rel} is {Image.open(p).size[0]}px wide, needs {size[1]}')
    elif size and Image.open(p).size != size:
        fails.append(f'{rel} is {Image.open(p).size}, needs {size}')
notes.append(f'{len(REQUIRED)} required files checked')

# 3. contrast
def lum(hx):
    hx = hx.lstrip('#'); c = [int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
for a, b in cfg.get('contrast_pairs', []):
    hi, lo = sorted((lum(a), lum(b)), reverse=True); r = (hi + 0.05) / (lo + 0.05)
    (fails if r < 4.5 else notes).append(f'contrast {a} on {b}: {r:.2f}:1' + (' (below 4.5:1)' if r < 4.5 else ''))
if not cfg.get('contrast_pairs'):
    fails.append('brand.json lists no contrast_pairs')

# 4. where the logo came from
src = cfg.get('logo_source') or {}
if src.get('kind') not in ('original', 'redraw'):
    fails.append('brand.json logo_source.kind must be "original" or "redraw"')
elif not src.get('approved_by'):
    notes.append(f'logo ({src["kind"]}) has no approved_by yet: the kit may not be used until the brand owner approves it')
else:
    notes.append(f'logo source: {src["kind"]}' + (f', approved by {src["approved_by"]}' if src.get('approved_by') else ''))

# 5. type licences
for f_ in cfg.get('fonts', []):
    if not f_.get('licence') or not f_.get('source'):
        fails.append(f'typeface {f_.get("family", "?")} has no licence or source')

try:
    sha = subprocess.run(['git', '-C', os.path.dirname(os.path.abspath(__file__)), 'rev-parse', 'HEAD'],
                         capture_output=True, text=True, timeout=10).stdout.strip() or 'unknown'
except Exception:
    sha = 'unknown'
import hashlib
def _sha(path):
    try:
        return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:16]
    except OSError:
        return 'missing'
CFG_DIR = os.path.dirname(os.path.abspath(sys.argv[2]))
inputs_line = f'Inputs: brand.json sha256 {_sha(sys.argv[2])}, layers.json sha256 {_sha(os.path.join(CFG_DIR, "layers.json"))}.'
unapproved = not src.get('approved_by')
first = ('hold: files pass; the logo has no approved_by yet' if unapproved else 'pass') if not fails else 'fail: ' + '; '.join(fails[:5]) + (f' (+{len(fails) - 5} more)' if len(fails) > 5 else '')
body = [first, '', f'Checked {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")} by kits/launch-kit/check_kit.py at brand-kit-builder- commit {sha}.', inputs_line, '']
body += [f'- FAIL: {x}' for x in fails] + [f'- ok: {x}' for x in notes]
open(os.path.join(KIT, 'kit-check.md'), 'w', encoding='utf-8').write('\n'.join(body) + '\n')
print(first)
sys.exit(1 if fails else 0)
