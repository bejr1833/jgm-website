# jgm.church — website

The public website of Joshua Gummalla Ministries. Plain HTML, CSS and JavaScript: no build step, no dependencies.
It is hosted on **Render** as a static site, next to the Django backend (`../backend`) and its Postgres database.
All three are defined in `../render.yaml`.

## Folder structure

```
frontend/
├── index.html            Homepage
├── 404.html              "Page not found" page
├── about/                About, Our Story, Mission & Vision, Leadership (+ their CSS)
├── ministries/           Ministries, Main Church, PLUG Youth, Kids Church, Branch Churches
├── programmes/           Programmes, LEGACY, CHAYAH
├── events/ connect/ give/
├── css/
│   ├── tokens.css        Design tokens: colours, fonts, spacing
│   ├── base.css          Reset, type classes (t-*), accessibility
│   ├── components.css    Header, menu, homepage sections, footer
│   ├── ministry-page.css Shared design of Main Church, PLUG Youth and Kids Church
│   └── *.css             Styles for one page each (give, connect, legacy, chayah, ...)
├── js/
│   ├── layout.js         The menu and footer, shared by every page (edit them here)
│   ├── main.js           Mobile menu, live stream tracker, footer year
│   ├── config.js         Backend address (local server or Render)
│   └── *.js              Page scripts (connect, give, events, updates)
├── assets/               Images and icons
├── favicon.ico, site.webmanifest, robots.txt, sitemap.xml
```

## Menu and footer

Every page includes the shared menu and footer from `js/layout.js`:

```html
<script src="/js/layout.js?v=1"></script>                    <!-- menu (inner pages) -->
<script src="/js/layout.js?v=1" data-header="site"></script> <!-- menu (pages with a photo hero) -->
<script src="/js/layout.js?v=1" data-part="footer"></script> <!-- footer -->
```

To add a page to the menu or change the footer, edit `js/layout.js` once, then raise `?v=` on every page
so visitors get the new version straight away.

## Run it locally

Open a terminal in this folder and start any static server:

```
python -m http.server 8080
```

Then visit http://localhost:8080. Forms and the live tracker call the backend at `http://127.0.0.1:8000` (see `js/config.js`).

## Deploy

Render deploys the site automatically when `main` changes (service **jgm-website**, root directory `frontend/`).
Security headers and caching are set in `../render.yaml`: images cache for a year, CSS and JS for an hour.
When you change a CSS or JS file, raise its `?v=` number in the pages so browsers fetch the new copy.

## Design tokens

All colours, fonts and sizes live in `css/tokens.css`. Change a token once and it updates everywhere.
