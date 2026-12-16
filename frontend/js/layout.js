/* ==========================================================================
   JGM — shared header and footer
   One copy of the menu and footer for every page. A page includes:
     <script src="/js/layout.js?v=1"></script>                    header (inner pages)
     <script src="/js/layout.js?v=1" data-header="site"></script> header (pages with a photo hero)
     <script src="/js/layout.js?v=1" data-part="footer"></script> footer
   The script writes the markup in place, before the page is painted.
   ========================================================================== */
(() => {
  'use strict';
  const me = document.currentScript;
  const path = location.pathname.replace(/index\.html$/, '');
  const current = (href) => (href === '/' ? path === '/' : path.startsWith(href)) ? ' aria-current="page"' : '';

  const link = ([href, label]) => `<li><a class="nav__link" href="${href}"${current(href)}>${label}</a></li>`;
  const dropdown = ([href, label, items]) => `<li class="nav__item nav__item--dropdown">
  <a class="nav__link" href="${href}"${current(href)}>${label}</a>
  <button class="nav__submenu-toggle" type="button" aria-expanded="false" aria-label="Show ${label} submenu"><span aria-hidden="true">&#9662;</span></button>
  <ul class="nav__submenu">${items.map(([h, l]) => `<li><a href="${h}">${l}</a></li>`).join('')}</ul>
</li>`;

  const menu = [
    ['/', 'Home'],
    ['/about/', 'About', [['/about/our-story/', 'Our Story'], ['/about/mission-vision/', 'Mission &amp; Vision'], ['/about/leadership/', 'Our Leadership']]],
    ['/ministries/', 'Ministries', [['/ministries/main/', 'Main Church'], ['/ministries/youth/', 'PLUG Youth Ministry'], ['/ministries/children/', 'Penuel Kids Church'], ['/ministries/our-churches/', 'JGM Branch Churches']]],
    ['/programmes/', 'Programmes', [['/programmes/legacy/', 'LEGACY'], ['/programmes/chayah/', 'CHAYAH Conference']]],
    ['/events/', 'Events'],
    ['/connect/', 'Connect'],
  ];

  const logo = (cls, w, h, lazy) => `<a class="${cls}" href="/" aria-label="Joshua Gummalla Ministries, home"><picture><source srcset="/assets/img/logo-jgm-dark.webp" type="image/webp"><img src="/assets/img/logo-jgm-dark.png" alt="Joshua Gummalla Ministries" width="${w}" height="${h}"${lazy ? ' loading="lazy"' : ''}></picture></a>`;

  const header = (type) => `<header class="${type}-header"><div class="${type}-header__inner">
${logo('site-header__logo', 189, 38)}
<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu"><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span></button>
<nav class="nav" id="site-nav" aria-label="Main"><ul class="nav__list">
${menu.map((m) => (m[2] ? dropdown(m) : link(m))).join('\n')}
</ul><a class="btn btn--give nav__give" href="/give/">Give</a></nav>
<a class="btn btn--give site-header__give" href="/give/">Give</a>
</div></header>`;

  const ext = 'target="_blank" rel="noopener noreferrer"';
  const footer = `<footer class="site-footer"><div class="site-footer__inner">
${logo('site-footer__logo', 169, 34, true)}
<address class="site-footer__contact" style="font-style:normal"><a href="https://maps.app.goo.gl/nMNhdSjjKDjgYb9k7" ${ext}>Penuel Gospel Church, Himagiri Nagar, Gandhamguda, Hyderabad, Telangana 500091</a> &middot; <a href="tel:+917095709709">+91 70957 09709</a> &middot; <a href="mailto:info@jgm.church">info@jgm.church</a></address>
<ul class="social" aria-label="Social media"><li><a href="https://www.youtube.com/@jgmpgc" ${ext}>YouTube</a></li><li><a href="https://www.instagram.com/jgmpgc/" ${ext}>Instagram</a></li><li><a href="https://www.facebook.com/share/1CjPTy7SgH/" ${ext}>Facebook</a></li></ul>
</div><p class="site-footer__legal">&copy; <span data-year>${new Date().getFullYear()}</span> Joshua Gummalla Ministries&reg;. All rights reserved.</p></footer>`;

  me.insertAdjacentHTML('beforebegin', me.dataset.part === 'footer' ? footer : header(me.dataset.header === 'site' ? 'site' : 'sub'));
})();
