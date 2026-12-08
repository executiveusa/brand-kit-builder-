"""Build a vector brand kit and launch pack from two config files.

    python3 build_launch_kit.py brand.json layers.json OUT_DIR

brand.json   name, slug, colours with roles, colour variants, lockups, fonts, launch copy
layers.json  the logo as filled vector paths: one path string per colour role, plus
             groups (for example mark / wordmark / tagline) made of roles

The master logo is built only from filled paths: no embedded images, no live text,
no strokes. Every PNG, PDF, icon and ad card is rendered from those paths.

Needs Python 3.10+, cairosvg, Pillow, numpy, pypdf. Run check_kit.py afterwards.
Derived from the MACS Digital Media kit builder (2026-12-08), made generic.
"""
import io, json, os, struct, sys, html, datetime
import numpy as np, cairosvg
from PIL import Image
from pypdf import PdfWriter, PdfReader

if len(sys.argv) != 4:
    sys.exit(__doc__)
BRAND, LAYERS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(BRAND, encoding='utf-8'))
lay = json.load(open(LAYERS, encoding='utf-8'))
ROLES, GROUPS = lay['roles'], lay['groups']
SLUG = cfg['slug']
FILES = []

# ------------------------------------------------------------------ helpers
def w(path, data, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        f.write(data)

def rec(path, what):
    FILES.append((os.path.relpath(path, OUT), what))

def raster(inner, vb, scale):
    x, y, wd, ht = vb
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {wd} {ht}" '
           f'width="{round(wd*scale)}" height="{round(ht*scale)}">{inner}</svg>')
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA')

def bounds(inner, vb=None, scale=None):
    vb = vb or tuple(lay.get('canvas', [-160, -80, 480, 280]))
    scale = scale or 2000 / vb[2]
    a = np.array(raster(inner, vb, scale))[..., 3]
    ys, xs = np.where(a > 0)
    if not len(xs):
        sys.exit('A logo group drew nothing inside layers.json "canvas"; widen the canvas.')
    return (vb[0] + xs.min() / scale, vb[1] + ys.min() / scale,
            vb[0] + (xs.max() + 1) / scale, vb[1] + (ys.max() + 1) / scale)

def group_inner(groups, fill):
    return ''.join(f'<path d="{ROLES[r]}" fill="{fill[r]}"/>' for g in groups for r in GROUPS[g])

BLACK = {r: '#000' for r in ROLES}
GB = {g: bounds(group_inner([g], BLACK)) for g in GROUPS}

def lockup_inner(name, fill):
    lk = cfg['lockups'][name]
    if lk.get('layout') != 'horizontal':
        return group_inner(lk['groups'], fill)
    word = [g for g in lk['groups'] if g != 'mark']
    wb = bounds(group_inner(word, BLACK)); mb = GB['mark']
    wh = wb[3] - wb[1]
    s = wh / (mb[3] - mb[1])
    gap = 0.32 * wh
    tx = wb[0] - gap - s * mb[2]
    ty = wb[1] - s * mb[1]
    return (f'<g transform="translate({tx:.3f},{ty:.3f}) scale({s:.5f})">{group_inner(["mark"], fill)}</g>'
            + group_inner(word, fill))

LB = {n: bounds(lockup_inner(n, BLACK)) for n in cfg['lockups']}

def lockup_svg(name, variant, pad=0.0):
    v = cfg['variants'][variant]
    x0, y0, x1, y1 = LB[name]
    p = pad * max(x1 - x0, y1 - y0)
    vb = (x0 - p, y0 - p, x1 - x0 + 2 * p, y1 - y0 + 2 * p)
    title = html.escape(f"{cfg['brand']} {cfg['lockups'][name]['label']} ({v['label']})")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0]:.3f} {vb[1]:.3f} {vb[2]:.3f} {vb[3]:.3f}" '
           f'width="{vb[2]:.3f}" height="{vb[3]:.3f}"><title>{title}</title>{lockup_inner(name, v["fill"])}</svg>')
    return svg, vb

def png_from_svg(svg, width, path=None):
    data = cairosvg.svg2png(bytestring=svg.encode(), output_width=width)
    if path:
        w(path, data, 'wb')
    return data

def rgb(hx):
    hx = hx.lstrip('#'); return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))

def lum(hx):
    def ch(c):
        c /= 255; return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(hx); return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)

def write_ase(colors, path):
    blocks = b''
    for c in colors:
        name = (c['name'] + '\0').encode('utf-16-be')
        body = struct.pack('>H', len(name) // 2) + name + b'RGB ' + struct.pack('>fff', *[v / 255 for v in rgb(c['hex'])]) + struct.pack('>H', 0)
        blocks += struct.pack('>HI', 1, len(body)) + body
    w(path, b'ASEF' + struct.pack('>HHI', 1, 0, len(colors)) + blocks, 'wb')

# ------------------------------------------------------------------ logo files
LOGO_DIRS = {'primary': '01_logo-primary', 'wordmark': '02_logo-wordmark', 'icon': '03_logo-icon', 'horizontal': '04_logo-horizontal'}
for n in cfg['lockups']:
    d = os.path.join(OUT, LOGO_DIRS.get(n, n))
    for vn in cfg['variants']:
        base = f'{SLUG}-{n}-{vn}'
        svg, vb = lockup_svg(n, vn)
        sp = os.path.join(d, 'svg', base + '.svg'); w(sp, svg); rec(sp, 'vector master (SVG)')
        pp = os.path.join(d, 'pdf', base + '.pdf'); os.makedirs(os.path.dirname(pp), exist_ok=True)
        cairosvg.svg2pdf(bytestring=svg.encode(), write_to=pp, output_width=vb[2] * 10, output_height=vb[3] * 10)
        rec(pp, 'vector (PDF, for print and design apps)')
        for pw in cfg.get('png_widths', [512, 1024, 2048, 4096]):
            p = os.path.join(d, 'png', f'{base}-{pw}w.png'); png_from_svg(svg, pw, p); rec(p, f'transparent PNG, {pw}px wide')

# ------------------------------------------------------------------ favicon and app icons
ic = cfg['app_icon']; icon_dir = os.path.join(OUT, '05_favicon-app-icons')
mb = GB[ic['group']]
icon_fill = cfg['variants'][ic['fill_variant']]['fill']

def square_icon(size, pad_frac, radius_frac=0.0, bg=ic['background']):
    mw, mh = mb[2] - mb[0], mb[3] - mb[1]
    side = max(mw, mh) / (1 - 2 * pad_frac)
    cx, cy = (mb[0] + mb[2]) / 2, (mb[1] + mb[3]) / 2
    vx, vy = cx - side / 2, cy - side / 2
    bgr = (f'<rect x="{vx:.3f}" y="{vy:.3f}" width="{side:.3f}" height="{side:.3f}" rx="{side*radius_frac:.3f}" fill="{bg}"/>'
           if bg else '')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.3f} {vy:.3f} {side:.3f} {side:.3f}" '
            f'width="{size}" height="{size}">{bgr}{group_inner([ic["group"]], icon_fill)}</svg>')

p = os.path.join(icon_dir, 'favicon.svg'); w(p, square_icon(32, 0.12, 0.18)); rec(p, 'browser tab icon (SVG)')
ico = []
for s in (16, 32, 48):
    p = os.path.join(icon_dir, f'favicon-{s}x{s}.png')
    ico.append(Image.open(io.BytesIO(png_from_svg(square_icon(s, 0.08, 0.18), s, p))).convert('RGBA')); rec(p, f'browser tab icon {s}px')
ico[-1].save(os.path.join(icon_dir, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)], append_images=ico[:-1])
rec(os.path.join(icon_dir, 'favicon.ico'), 'browser tab icon (ICO, 16/32/48)')
for name, s, pad in (('apple-touch-icon', 180, 0.14), ('android-chrome-192x192', 192, 0.14),
                     ('android-chrome-512x512', 512, 0.14), ('maskable-icon-512x512', 512, 0.24),
                     ('app-icon-1024x1024', 1024, 0.16)):
    p = os.path.join(icon_dir, f'{name}.png'); png_from_svg(square_icon(s, pad), s, p); rec(p, f'app or home-screen icon {s}px')
w(os.path.join(icon_dir, 'site.webmanifest'), json.dumps({'name': cfg['brand'], 'short_name': cfg.get('short_name', cfg['brand']), 'icons': [
    {'src': '/android-chrome-192x192.png', 'sizes': '192x192', 'type': 'image/png'},
    {'src': '/android-chrome-512x512.png', 'sizes': '512x512', 'type': 'image/png'},
    {'src': '/maskable-icon-512x512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}],
    'theme_color': ic['background'], 'background_color': ic['background'], 'display': 'standalone'}, indent=2))
rec(os.path.join(icon_dir, 'site.webmanifest'), 'web app manifest')
w(os.path.join(icon_dir, 'head-snippet.html'), '\n'.join([
    '<link rel="icon" href="/favicon.ico" sizes="48x48">', '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
    '<link rel="apple-touch-icon" href="/apple-touch-icon.png">', '<link rel="manifest" href="/site.webmanifest">',
    '<meta property="og:image" content="/og-image-1200x630.png">', '']))
rec(os.path.join(icon_dir, 'head-snippet.html'), 'HTML tags for a developer')

# ------------------------------------------------------------------ colour files
cd = os.path.join(OUT, '06_colour')
colors = cfg['colors']
w(os.path.join(cd, f'{SLUG}-colours.css'), ':root {\n' + ''.join(
    f'  --{SLUG}-{c["key"]}: {c["hex"]}; /* {c["name"]}: {c["role"]} */\n' for c in colors) + '}\n')
pairs = [{'text': a, 'background': b, 'ratio': round(contrast(a, b), 2)} for a, b in cfg.get('contrast_pairs', [])]
w(os.path.join(cd, f'{SLUG}-colours.json'), json.dumps({'colors': [{**c, 'rgb': rgb(c['hex'])} for c in colors],
                                                       'contrast_pairs': pairs}, indent=2))
write_ase(colors, os.path.join(cd, f'{SLUG}-colours.ase'))
for f_, what in ((f'{SLUG}-colours.css', 'colour variables for developers'), (f'{SLUG}-colours.json', 'colour values, roles and contrast pairs'),
                 (f'{SLUG}-colours.ase', 'swatches for Adobe and Affinity apps')):
    rec(os.path.join(cd, f_), what)

# ------------------------------------------------------------------ type
td = os.path.join(OUT, '07_typography')
w(os.path.join(td, 'fonts.json'), json.dumps(cfg['fonts'], indent=2, ensure_ascii=False)); rec(os.path.join(td, 'fonts.json'), 'typefaces, roles, licences and sources')

# ------------------------------------------------------------------ launch pack: social and ad cards
LAUNCH = cfg.get('launch', {})
CARDS = [
    ('08_social', 'og-image-1200x630', 1200, 630, 'link-share image'),
    ('09_meta-ads', 'meta-square-1080x1080', 1080, 1080, 'Meta ad, 1:1'),
    ('09_meta-ads', 'meta-portrait-1440x1800', 1440, 1800, 'Meta ad, 4:5'),
    ('09_meta-ads', 'meta-story-1080x1920', 1080, 1920, 'Meta stories and reels, 9:16'),
    ('10_google-ads', 'google-landscape-1200x628', 1200, 628, 'Google responsive display, 1.91:1'),
    ('10_google-ads', 'google-square-1200x1200', 1200, 1200, 'Google responsive display, 1:1'),
    ('10_google-ads', 'google-portrait-900x1600', 900, 1600, 'Google responsive display, 9:16'),
]

def card_svg(wd, ht, variant, headline, cta, font):
    v = cfg['variants'][variant]
    name = 'horizontal' if 'horizontal' in cfg['lockups'] and wd / ht > 1.4 else 'primary'
    x0, y0, x1, y1 = LB[name]
    lw, lh = x1 - x0, y1 - y0
    margin = 0.08 * min(wd, ht)
    s = min((wd - 2 * margin) * (0.55 if wd >= ht else 0.7) / lw, ht * 0.28 / lh)
    tx, ty = margin - x0 * s, margin - y0 * s
    size = round(min(wd, ht) * (0.075 if wd >= ht else 0.065))
    ink = LAUNCH.get('text_on_' + variant, v.get('text', '#FFFFFF'))
    lines, line = [], ''
    for word in headline.split():
        test = (line + ' ' + word).strip()
        if len(test) * size * 0.55 > wd - 2 * margin and line:
            lines.append(line); line = word
        else:
            line = test
    lines.append(line)
    base = ht - margin - size * 1.9 - (len(lines) - 1) * size * 1.15
    txt = ''.join(f'<text x="{margin:.1f}" y="{base + i*size*1.15:.1f}" font-family="{html.escape(font)}" font-size="{size}" '
                  f'font-weight="700" fill="{ink}">{html.escape(t)}</text>' for i, t in enumerate(lines))
    if cta:
        txt += (f'<text x="{margin:.1f}" y="{ht - margin:.1f}" font-family="{html.escape(font)}" font-size="{round(size*0.55)}" '
                f'font-weight="600" fill="{LAUNCH.get("cta_color", ink)}">{html.escape(cta)}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wd} {ht}" width="{wd}" height="{ht}">'
            f'<rect width="{wd}" height="{ht}" fill="{v["preview_bg"]}"/>'
            f'<g transform="translate({tx:.2f},{ty:.2f}) scale({s:.5f})">{lockup_inner(name, v["fill"])}</g>{txt}</svg>')

card_variant = LAUNCH.get('card_variant', next(iter(cfg['variants'])))
headline = LAUNCH.get('headline') or '[headline from stage 04]'
cta = LAUNCH.get('cta', '')
font = LAUNCH.get('font_family', 'sans-serif')
for folder, name, wd, ht, what in CARDS:
    svg = card_svg(wd, ht, card_variant, headline, cta, font)
    sp = os.path.join(OUT, folder, 'source', name + '.svg'); w(sp, svg); rec(sp, what + ' (editable source; text is live)')
    pp = os.path.join(OUT, folder, name + '.png'); png_from_svg(svg, wd, pp); rec(pp, what)
for s in (400, 800):
    p = os.path.join(OUT, '08_social', f'social-avatar-{s}x{s}.png'); png_from_svg(square_icon(s, 0.16), s, p); rec(p, f'social profile picture {s}px')
for name, wd, ht, lockup in (('google-logo-1200x1200', 1200, 1200, 'icon'), ('google-logo-1200x300', 1200, 300, 'horizontal')):
    lk = lockup if lockup in cfg['lockups'] else 'primary'
    svg, vb = lockup_svg(lk, LAUNCH.get('logo_variant', 'fullcolor-on-light'))
    x0, y0, x1, y1 = LB[lk]
    s = min(wd * 0.84 / (x1 - x0), ht * 0.84 / (y1 - y0))
    tx, ty = (wd - (x1 - x0) * s) / 2 - x0 * s, (ht - (y1 - y0) * s) / 2 - y0 * s
    bg = cfg['variants'][LAUNCH.get('logo_variant', 'fullcolor-on-light')]['preview_bg']
    full = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wd} {ht}" width="{wd}" height="{ht}"><rect width="{wd}" height="{ht}" fill="{bg}"/>'
            f'<g transform="translate({tx:.2f},{ty:.2f}) scale({s:.5f})">{lockup_inner(lk, cfg["variants"][LAUNCH.get("logo_variant", "fullcolor-on-light")]["fill"])}</g></svg>')
    p = os.path.join(OUT, '10_google-ads', name + '.png'); png_from_svg(full, wd, p); rec(p, f'Google ad logo {wd}x{ht}')

# ------------------------------------------------------------------ contact sheet and short guide
sheet_svgs = [lockup_svg(n, v)[0] for n in cfg['lockups'] for v in cfg['variants']]
thumbs = [Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=360))).convert('RGBA') for s in sheet_svgs]
cols, cell = len(cfg['variants']), (420, 300)
rows = (len(thumbs) + cols - 1) // cols
sheet = Image.new('RGB', (cols * cell[0], rows * cell[1]), 'white')
for i, (t, vn) in enumerate(zip(thumbs, [v for _ in cfg['lockups'] for v in cfg['variants']])):
    x, y = (i % cols) * cell[0], (i // cols) * cell[1]
    sheet.paste(Image.new('RGB', cell, cfg['variants'][vn]['preview_bg']), (x, y))
    t.thumbnail((cell[0] - 60, cell[1] - 60))
    sheet.paste(t, (x + (cell[0] - t.width) // 2, y + (cell[1] - t.height) // 2), t)
sheet.save(os.path.join(OUT, 'CONTACT-SHEET.png')); rec(os.path.join(OUT, 'CONTACT-SHEET.png'), 'every logo version on one page')

PW, PH = 1100, 850
def page(title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}"><rect width="{PW}" height="{PH}" fill="#FFFFFF"/>'
            f'<text x="60" y="90" font-family="sans-serif" font-size="34" font-weight="700" fill="#111">{html.escape(title)}</text>{body}</svg>')
def lines(x, y, items, size=15):
    return ''.join(f'<text x="{x}" y="{y + i*size*1.6:.0f}" font-family="sans-serif" font-size="{size}" fill="#222">{html.escape(t)}</text>' for i, t in enumerate(items))
pages = []
v0 = next(iter(cfg['variants']))
logo, vb = lockup_svg('primary', 'fullcolor-on-light' if 'fullcolor-on-light' in cfg['variants'] else v0)
s = min(700 / vb[2], 380 / vb[3])
pages.append(page(f"{cfg['brand']} brand kit", f'<g transform="translate(200,200) scale({s:.4f}) translate({-vb[0]:.3f},{-vb[1]:.3f})">'
                  + logo.split('</title>', 1)[1].rsplit('</svg>', 1)[0] + '</g>'
                  + lines(60, 680, [f"Version {cfg.get('version', '0.1')} - {cfg.get('date', datetime.date.today().isoformat())}", cfg.get('status', '')] + cfg.get('notes', []))))
sw = ''.join(f'<rect x="60" y="{140 + i*70}" width="120" height="50" fill="{c["hex"]}" stroke="#ccc"/>'
             + lines(200, 170 + i * 70, [f'{c["name"]}  {c["hex"]}  {c["role"]}'], 15) for i, c in enumerate(colors[:9]))
sw += lines(620, 170, ['Contrast pairs'] + [f'{p["text"]} on {p["background"]}: {p["ratio"]}:1' for p in pairs])
pages.append(page('Colour', sw))
pages.append(page('Type', lines(60, 170, [f'{f["role"]}: {f["family"]} {f.get("weights", "")}  licence {f.get("licence", "MISSING")}  {f.get("source", "")}' for f in cfg['fonts']])))
pages.append(page('Launch pack', lines(60, 170, [f'{name}: {what}' for _, name, _, _, what in CARDS]
                  + ['google-logo-1200x1200 and google-logo-1200x300: Google ad logos', 'social-avatar 400 and 800: profile pictures',
                     'Ad headlines come from the approved copy; nothing is uploaded or paid for without the owner\'s yes.'])))
wr = PdfWriter()
for pg in pages:
    for p_ in PdfReader(io.BytesIO(cairosvg.svg2pdf(bytestring=pg.encode()))).pages:
        wr.add_page(p_)
gp = os.path.join(OUT, f'{SLUG}-brand-guide.pdf'); os.makedirs(OUT, exist_ok=True)
with open(gp, 'wb') as f:
    wr.write(f)
rec(gp, 'short brand guide (PDF)')

# ------------------------------------------------------------------ manifest
w(os.path.join(OUT, 'brand-kit.manifest.json'), json.dumps({'brand': cfg['brand'], 'slug': SLUG, 'version': cfg.get('version'),
    'built': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'files': [{'path': p, 'what': d} for p, d in FILES]}, indent=2))
print(f'{len(FILES)} files written to {OUT}')
