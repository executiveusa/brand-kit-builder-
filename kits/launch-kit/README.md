# Launch kit

One command turns a vector logo and a brand config into everything a product needs to launch: logo files, web and app icons, colour and type files, social images, Meta and Google ad cards, a short guide and a contact sheet. A second command checks it.

It is the generator behind stage 05 of the Vibe design workflow in executiveusa/vibe-engineering (`skills/workflows/w5-web-design/_shared/brand-kit.md` holds the contract). In this studio it packages approved design truth for `40_deliver/` (see `studio/_system/skills/design-delivery/SKILL.md`).

## The master logo rule

The master logo is vector: filled paths only, no embedded raster image, no live text, no strokes. A raster image is never the master. When only a small raster logo exists, redraw it as paths in `layers.json` and mark the kit a redraw that needs the client's approval. `check_kit.py` fails any master SVG that breaks this rule.

## Run it

```bash
python3 -m pip install -r kits/launch-kit/requirements.txt
python3 kits/launch-kit/build_launch_kit.py brand.json layers.json OUT_DIR
python3 kits/launch-kit/check_kit.py OUT_DIR brand.json
```

Python 3.10 or newer. `check_kit.py` writes `OUT_DIR/kit-check.md`; its first line is `pass` or `fail: <reasons>`. Try it on the fixture in `example/` (a test shape, not a design).

## Inputs

- `layers.json`: `roles` (one filled path string per colour role), `groups` (for example `mark`, `wordmark`, `tagline`, each a list of roles) and an optional `canvas` box that contains every path.
- `brand.json`: `brand`, `slug`, `colors` (key, name, hex, role), `contrast_pairs` (text and background hex pairs), `variants` (fill per role and a preview background), `lockups` (`primary`, `wordmark` and `icon` are required; `horizontal` is optional), `app_icon`, `fonts` (role, family, weights, licence, source) and `launch` (headline, call to action, card variant, logo variant, font family). See `example/brand.json`.

## Outputs

| Folder | Contents |
| --- | --- |
| `01_logo-primary/` to `04_logo-horizontal/` | Each lockup in every colour variant: SVG master, PDF, transparent PNG at the widths in `png_widths` |
| `05_favicon-app-icons/` | `favicon.ico` (16, 32, 48), `favicon.svg`, Apple touch 180, Android 192 and 512, maskable 512, app icon 1024, `site.webmanifest`, `head-snippet.html` |
| `06_colour/` | CSS variables, JSON with roles and contrast ratios, ASE swatches |
| `07_typography/` | `fonts.json` with each face's licence and source (font files are added by hand when their licence allows) |
| `08_social/` | Link-share image 1200x630, profile pictures 400 and 800 |
| `09_meta-ads/` | 1:1 1080x1080, 4:5 1440x1800, 9:16 1080x1920, each with an editable SVG source |
| `10_google-ads/` | 1.91:1 1200x628, 1:1 1200x1200, 9:16 900x1600, logos 1200x1200 and 1200x300 |
| root | `<slug>-brand-guide.pdf`, `CONTACT-SHEET.png`, `brand-kit.manifest.json`, and `kit-check.md` after the check |

Sizes follow Meta's and Google's published guidance as read on 2026-12-08: [Meta link-share images](https://developers.facebook.com/documentation/sharing/webmasters/images), [Meta minimum ad image sizes](https://www.facebook.com/business/help/469767027114079), [Meta aspect ratios](https://www.facebook.com/business/help/103816146375741), [Google responsive display ads](https://support.google.com/google-ads/answer/7005917), [Google best practices](https://support.google.com/google-ads/answer/9823397). Check them again before a paid campaign.

The ad cards are plain starting templates: brand colour, logo, headline and call to action from `brand.json`. Their words come from the approved copy; the final layout is designed and reviewed in the build. Nothing here uploads, publishes or spends anything.

## Origin

Generalized from the MACS Digital Media kit builder written on 2026-12-08, with the client-specific guide pages removed and the launch pack and checker added.
