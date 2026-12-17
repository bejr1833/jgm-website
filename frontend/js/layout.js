/* ==========================================================================
   JGM — shared header and footer
   One copy of the menu and footer for every page. A page includes:
     <script src="/js/layout.js?v=2"></script>                    header (inner pages)
     <script src="/js/layout.js?v=2" data-header="site"></script> header (pages with a photo hero)
     <script src="/js/layout.js?v=2" data-part="footer"></script> footer
   The script writes the markup in place, before the page is painted.
   The footer call also starts the scroll-reveal animation for the page.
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
  ];

  const actions = (cls) => `<a class="btn btn--give btn--connect ${cls}" href="/connect/"${current('/connect/')}>Connect</a><a class="btn btn--give ${cls}" href="/give/"${current('/give/')}>Give</a>`;

  const logo = (cls, w, h, lazy) => `<a class="${cls}" href="/" aria-label="Joshua Gummalla Ministries, home"><picture><source srcset="/assets/img/logo-jgm-dark.webp" type="image/webp"><img src="/assets/img/logo-jgm-dark.png" alt="Joshua Gummalla Ministries" width="${w}" height="${h}"${lazy ? ' loading="lazy"' : ''}></picture></a>`;

  const header = (type) => `<header class="${type}-header"><div class="${type}-header__inner">
${logo('site-header__logo', 189, 38)}
<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu"><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span></button>
<nav class="nav" id="site-nav" aria-label="Main"><ul class="nav__list">
${menu.map((m) => (m[2] ? dropdown(m) : link(m))).join('\n')}
</ul>${actions('nav__give')}</nav>
<div class="site-header__actions">${actions('site-header__give')}</div>
</div></header>`;

  const ext = 'target="_blank" rel="noopener noreferrer"';
  const footer = `<footer class="site-footer"><div class="site-footer__inner">
${logo('site-footer__logo', 169, 34, true)}
<address class="site-footer__contact" style="font-style:normal"><a href="https://www.google.com/maps/search/?api=1&amp;query=Penuel+Gospel+Church%2C+Himagiri+Nagar%2C+Gandhamguda%2C+Hyderabad+500091" ${ext}>Penuel Gospel Church, Himagiri Nagar, Gandhamguda, Hyderabad, Telangana 500091</a> &middot; <a href="tel:+917095709709">+91 70957 09709</a> &middot; <a href="mailto:info@jgm.church">info@jgm.church</a></address>
<ul class="social" aria-label="Social media"><li><a href="https://www.youtube.com/@jgmpgc" ${ext}>YouTube</a></li><li><a href="https://www.instagram.com/jgmpgc/" ${ext}>Instagram</a></li><li><a href="https://www.facebook.com/share/1CjPTy7SgH/" ${ext}>Facebook</a></li></ul>
</div><p class="site-footer__legal">&copy; <span data-year>${new Date().getFullYear()}</span> Joshua Gummalla Ministries&reg;. All rights reserved.</p></footer>`;

  me.insertAdjacentHTML('beforebegin', me.dataset.part === 'footer' ? footer : header(me.dataset.header === 'site' ? 'site' : 'sub'));
  if (me.dataset.part === 'footer') { reveal(); counters(); }

  /* Numbers marked data-count count up from a lower value when they come into view.
     Years start 40 below their value; other numbers start from 0. */
  function counters() {
    const els = document.querySelectorAll('[data-count]');
    if (!els.length || !('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const el = e.target, final = el.dataset.final, m = final.match(/^([\d,]+)(.*)$/);
      const end = +m[1].replace(/,/g, ''), comma = m[1].includes(','), suffix = m[2];
      const start = end > 1900 && end < 2100 ? end - 40 : 0, t0 = performance.now(), dur = 1600;
      const step = (t) => {
        const p = Math.min(1, (t - t0) / dur), v = Math.round(start + (end - start) * (1 - Math.pow(1 - p, 3)));
        el.textContent = (comma ? v.toLocaleString('en-US') : v) + suffix;
        if (p < 1) requestAnimationFrame(step); else el.textContent = final;
      };
      requestAnimationFrame(step);
    }), { threshold: 0.4 });
    els.forEach((el) => {
      const final = el.textContent.trim(), m = final.match(/^([\d,]+)(.*)$/);
      if (!m) return;
      el.dataset.final = final;
      el.style.fontVariantNumeric = 'tabular-nums';
      io.observe(el);
    });
  }

  /* Content below the first screen rises in as it is scrolled to. Anything
     already on screen is left alone, so the page never flashes or waits. */
  function reveal() {
    if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const groups = 'ul, ol, [class*="grid"], [class*="list"], [class*="slots"], [class*="channels"]';
    const targets = new Set();
    document.querySelectorAll('section').forEach((section) => {
      if (section.closest('header, footer, .hero, [class*="-hero"]') || section.parentElement.closest('section')) return;
      let blocks = [...section.children];
      if (blocks.length === 1 && blocks[0].children.length) blocks = [...blocks[0].children];
      blocks.forEach((el) => {
        if (el.matches(groups) && el.children.length > 1) [...el.children].forEach((child, i) => {
          child.style.setProperty('--reveal-delay', `${Math.min(i, 6) * 80}ms`);
          targets.add(child);
        });
        else targets.add(el);
      });
    });
    const fold = innerHeight;
    const io = new IntersectionObserver((entries) => entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      io.unobserve(el);
      el.classList.add('is-in');
      // Hand control back to the element's own hover transitions once it has arrived.
      setTimeout(() => { el.classList.remove('reveal', 'is-in'); el.style.removeProperty('--reveal-delay'); }, 1400);
    }), { rootMargin: '0px 0px -8% 0px' });
    targets.forEach((el) => {
      if (el.matches('script, style, .mp-fade') || el.getBoundingClientRect().top < fold) return;
      el.classList.add('reveal');
      io.observe(el);
    });
  }
})();
