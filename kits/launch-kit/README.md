# Launch kit

One command turns a vector logo and a brand config into everything a product needs to launch: logo files, web and app icons, colour and type files, social images, Meta and Google ad cards, a short guide and a contact sheet. A second command checks it.

It is the generator behind stage 05 of the Vibe design workflow in executiveusa/vibe-engineering (`skills/workflows/w5-web-design/_shared/brand-kit.md` says when the stage uses it; this README is the one home for the files and sizes; the master logo rule is repeated in both repositories on purpose so each stands alone). In this studio it packages approved design truth for `40_deliver/` (see `studio/_system/skills/design-delivery/SKILL.md`).

## The master logo rule

The master logo is vector: filled shapes only (paths, or rect, circle, ellipse and polygon), no embedded raster image, no live text, no strokes. A raster image is never the master. When only a small raster logo exists, redraw it as paths in `layers.json` and mark the kit a redraw that needs the brand owner's approval (the client, for client work). `check_kit.py` fails any master SVG that breaks this rule.

## Where it runs, who approves, what comes next

| | In a vibe-engineering W5 run | In this studio |
| --- | --- | --- |
| Inputs (`{run}` is defined in vibe-engineering `skills/workflows/w5-web-design/_shared/runs.md`) | `{run}/05_brand-kit/brand.json` and `{run}/05_brand-kit/layers.json` | `studio/projects/<tenant>/<project>/40_deliver/launch-kit/brand.json` and `layers.json`, once gate G4 has passed |
| `OUT_DIR` | `{run}/05_brand-kit/kit/` | `studio/projects/<tenant>/<project>/40_deliver/launch-kit/kit/` |
| Who approves the logo | The brand's owner (the client, for client work), recorded in `logo_source.approved_by` | The client, recorded in `logo_source.approved_by` |
| Next step | W5 stage 06 finishes the ad cards inside the build | `50_publish` packages the kit for the client |

The builder never approves its own kit: `check_kit.py` checks the files, and a person approves the logo.

## Redrawing a raster logo

When the only logo is a raster file (a PNG, a JPG or a screenshot):

1. Trace it into filled paths, one path per colour role, in `layers.json`. Keep the source file and the trace side by side for comparison.
2. Set `logo_source` in `brand.json` to `{"kind": "redraw", "note": "<what it was redrawn from>"}` and leave `approved_by` out until the brand owner approves it.
3. Build and check the kit. Its first line reads `hold:` while the logo is unapproved, and the kit may not be used until the brand's owner has compared the redraw with the original and `approved_by` names them.

`"kind": "original"` means vector artwork that was never a raster: the brand's existing vector logo, or a mark drawn new as vector for this brand. `"kind": "redraw"` means it was traced from a raster file. Either kind needs `approved_by` before the check reads `pass`.

## Process

Follow the redraw steps above when the only logo is a raster file. Then, from the root of this repository on branch `launch-kit` (or `main` once it has merged), with `brand.json` and `layers.json` in the same folder, run:

```bash
python3 -m pip install -r kits/launch-kit/requirements.txt
python3 kits/launch-kit/build_launch_kit.py brand.json layers.json OUT_DIR
python3 kits/launch-kit/check_kit.py OUT_DIR brand.json
```

Python 3.10 or newer, and the system Cairo library that cairosvg needs (for example `sudo apt-get install -y libcairo2` on Debian or Ubuntu, `brew install cairo` on macOS). Try it on the fixture in `example/` (a test shape, not a design). Its `logo_source` has no `approved_by`, so its check reads `hold:`; never copy an approval from anywhere.

## Inputs

- `layers.json`: `roles` (one filled path string per colour role), `groups` (for example `mark`, `wordmark`, `tagline`, each a list of roles) and an optional `canvas` box that contains every path.
- `brand.json`: `brand`, `slug`, `colors` (key, name, hex, role), `contrast_pairs` (text and background hex pairs), `variants` (fill per role and a preview background; the keys `fullcolor-on-light`, `fullcolor-on-dark`, `black` and `white` are required), `png_widths` (optional; default 512, 1024, 2048 and 4096), `lockups` (`primary`, `wordmark` and `icon` are required; `horizontal` is optional), `app_icon`, `fonts` (role, family, weights, licence, source) and `launch` (headline, call to action, card variant, logo variant, font family). `logo_source` (`kind` is `original` or `redraw`, plus `note` and `approved_by`). See `example/brand.json`.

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

## Check

`check_kit.py OUT_DIR brand.json` writes `OUT_DIR/kit-check.md`. Its first line is `pass`, `hold: <reason>` or `fail: <reasons>`; it also records the time, this repository's commit and short hashes of `brand.json` and the `layers.json` beside it. It fails when a master SVG holds anything but filled shapes, a required file is missing or the wrong size, a contrast pair is under 4.5:1, a typeface has no licence or source, or `logo_source` is missing. A `pass` is stale when either input no longer matches its recorded hash: run the check again. The first line is `pass` only when every file passes and `logo_source.approved_by` names who approved the logo. When the files pass but nobody has approved the logo yet, it reads `hold: files pass; the logo has no approved_by yet` and the kit may not be used. A builder never fills in `approved_by` for itself.
