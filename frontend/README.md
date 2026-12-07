# jgm.church — Royal Night homepage

Production source for the Joshua Gummalla Ministries homepage (the *Royal Night* design).
Plain HTML, CSS and JavaScript: no build step, no dependencies. Netlify serves it as-is.

## Folder structure

```
jgm-website/
├── index.html               Homepage (Royal Night)
├── 404.html                 "Page not found" page (Netlify uses it automatically)
├── css/
│   ├── tokens.css           Design tokens: colours, fonts, type scale, spacing
│   ├── base.css             Reset, type classes (t-*), accessibility, motion
│   └── components.css       Header, hero, strip, stats, programmes, ministries, CTA, footer
├── js/
│   └── main.js              Mobile menu, live tracker countdown, footer year
├── assets/
│   ├── img/
│   │   ├── logo-jgm-dark.webp/.png      Logo for dark backgrounds (header, footer)
│   │   ├── logo-jgm-official.png        Original-colour logo (light backgrounds, SEO)
│   │   ├── success-lettering.webp/.png  "Success" script from the church wall
│   │   └── og-image.jpg                 Image shown when the link is shared
│   └── icons/                           Favicons and app icons
├── favicon.ico
├── site.webmanifest
├── robots.txt
├── sitemap.xml
└── netlify.toml             Security headers, caching, www → jgm.church redirect
```

## Run it locally

Open a terminal in this folder and start any static server, for example:

```
python -m http.server 8080
```

Then visit http://localhost:8080. (Opening `index.html` by double-clicking also mostly works, but the `/css/...` paths need a server.)

## Deploy to Netlify

1. Push this folder to a GitHub repository.
2. In Netlify: **Add new site → Import from Git →** choose the repo. Leave the build command empty; the publish directory is `.` (already set in `netlify.toml`).
3. **Domain management → Add domain:** `jgm.church` and `www.jgm.church`.
4. In **GoDaddy DNS**, add only the A record (`@`) and CNAME (`www`) that Netlify shows. **Do not change the nameservers or the MX/TXT records** — they run info@jgm.church.

## Filling in content

Every placeholder is marked in `index.html` with a `TODO(content)` comment. Search for `[` to find them all:

| Placeholder | Where |
|---|---|
| `[TIME]` + `data-service-time="10:00"` | Service strip — the countdown uses `data-service-time` (24-hour, IST) |
| `[AREA, CITY]` and its `href` | Service strip — address and Google Maps link |
| `[KEY SCRIPTURE…]`, `[Book chapter:verse]` | Scripture section |
| `[YEAR]`, `[N]` | Statistics band |
| `[DAY] · [TIME]` | Programmes |
| `[One line about…]` | Ministry cards |
| `[ADDRESS]`, social `href="#"` | Footer |

**Photos**
- Hero: save as `assets/img/hero.webp` (about 1920px wide, under 300 KB) and add `style="background-image:url('/assets/img/hero.webp')"` to `<section class="hero">`.
- Ministries: add `style="background-image:url('/assets/img/ministry-main.webp')"` to each `.ministry-card`.

**Hero buttons:** remove the `hidden` attribute from `<div class="hero__actions">` to show "Join us this Sunday" and "Watch live".

## Design tokens

All colours, fonts and sizes live in `css/tokens.css`. Change a token once and it updates everywhere, e.g. `--c-bg-hero` for the hero blue or `--fs-vision` for the vision line size.

## What changed from the canvas design (audit fixes)

- Mobile menu (hamburger) below 900px, with Escape to close.
- Hero height adapts to the screen (`100svh`) instead of a fixed 820px.
- Scripture lockup stacks on phones so "Success" never overlaps the vision line.
- Service strip dividers work when stacked (gap-based, not borders).
- Keyboard focus outlines, a skip link, `aria` labels on icons and the menu.
- One glow filter instead of three stacked filters; animations stop for "reduce motion".
- Images resized and served as WebP (logo ~27 KB instead of ~175 KB; "Success" ~17 KB instead of ~104 KB).
- SEO: description, Open Graph image, favicons, manifest, sitemap, robots, `Church` structured data.
- Links point to the planned pages (`/about/`, `/ministries/`, …); until those exist they show the 404 page.

## Next steps (from the integration plan)

1. Content: fill the placeholders and add photos.
2. Fonts: self-host the four Google Fonts (subset Noto Serif Telugu) for faster loading.
3. Remaining pages: About, Ministries, Programmes, Events, Connect, Give, legal pages.
4. Integrations: `/api/live` (YouTube), Netlify Forms for prayer/enquiries, Razorpay functions.
   When `/api/live` exists, set `liveApiEnabled: true` in `js/main.js`.
