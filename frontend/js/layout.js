/* ==========================================================================
   JGM — shared header and footer
   One copy of the menu and footer for every page. A page includes:
     <script src="/js/layout.js?v=6"></script>                    header (inner pages)
     <script src="/js/layout.js?v=6" data-header="site"></script> header (pages with a photo hero)
     <script src="/js/layout.js?v=6" data-part="footer"></script> footer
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

  /* Service times as a slow news scroller under the menu (homepage and Main Church). */
  const times = [
    ['Sunday', '6:00 AM', 'First service', 'In person'],
    ['Sunday', '8:00 AM', 'Second service', 'In person &amp; live'],
    ['Sunday', '10:00 AM', 'Third service', 'In person'],
    ['Sunday', '6:00 PM', 'Evening service', 'In person &amp; live'],
    ['Mon – Sat', '5:00 AM', 'Prayer Warfare', 'Live on YouTube'],
    ['Friday', '6:00 PM', 'Fasting prayer', 'Live on YouTube'],
  ];
  const tickItems = (hidden) => `<ul class="ticker__list"${hidden ? ' aria-hidden="true"' : ''}>${times.map(([d, t, n, w]) => `<li class="ticker__item"><b>${d} ${t}</b> ${n} <span>${w}</span></li>`).join('')}<li class="ticker__item"><b>Penuel Gospel Church</b> Himagiri Nagar, Gandhamguda, Hyderabad</li></ul>`;
  const ticker = `<div class="ticker" role="region" aria-label="Service times"><span class="ticker__tag">Service times</span><div class="ticker__track"><div class="ticker__move">${tickItems(false)}${tickItems(true)}</div></div></div>`;

  const header = (type) => `<header class="${type}-header"><div class="${type}-header__inner">
${logo('site-header__logo', 189, 38)}
<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu"><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span><span class="nav-toggle__bar"></span></button>
<nav class="nav" id="site-nav" aria-label="Main"><ul class="nav__list">
${menu.map((m) => (m[2] ? dropdown(m) : link(m))).join('\n')}
</ul>${actions('nav__give')}</nav>
<div class="site-header__actions">${actions('site-header__give')}</div>
</div>${me.hasAttribute('data-ticker') ? ticker : ''}</header>`;

  const ext = 'target="_blank" rel="noopener noreferrer"';
  const svg = (d, vb = '0 0 24 24') => `<svg viewBox="${vb}" width="20" height="20" aria-hidden="true" focusable="false">${d}</svg>`;
  const icon = {
    pin: svg('<path fill="currentColor" d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7Zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5Z"/>'),
    phone: svg('<path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"/>'),
    mail: svg('<path fill="currentColor" d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2Zm0 4.2-8 5-8-5V6l8 5 8-5v2.2Z"/>'),
    youtube: svg('<path fill="#FF0000" d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8Z"/><path fill="#fff" d="m9.6 15.6 6.2-3.6-6.2-3.6v7.2Z"/>'),
    instagram: svg('<defs><radialGradient id="ig-g" cx="30%" cy="107%" r="150%"><stop offset="0" stop-color="#fdf497"/><stop offset=".05" stop-color="#fdf497"/><stop offset=".45" stop-color="#fd5949"/><stop offset=".6" stop-color="#d6249f"/><stop offset=".9" stop-color="#285AEB"/></radialGradient></defs><rect width="24" height="24" rx="6" fill="url(#ig-g)"/><rect x="5" y="5" width="14" height="14" rx="4.2" fill="none" stroke="#fff" stroke-width="1.8"/><circle cx="12" cy="12" r="3.3" fill="none" stroke="#fff" stroke-width="1.8"/><circle cx="16.4" cy="7.6" r="1.1" fill="#fff"/>'),
    facebook: svg('<circle cx="12" cy="12" r="12" fill="#1877F2"/><path fill="#fff" d="M13.4 24v-8.4h2.8l.4-3.3h-3.2v-2.1c0-.9.3-1.6 1.6-1.6h1.7V5.7c-.3 0-1.3-.1-2.5-.1-2.5 0-4.1 1.5-4.1 4.3v2.4H7.3v3.3h2.8V24h3.3Z"/>'),
  };
  const contact = (href, ico, text, extra = '') => `<li><a class="footer-contact" href="${href}"${extra}><span class="footer-contact__icon">${ico}</span><span>${text}</span></a></li>`;
  const social = (href, ico, name) => `<li><a class="social__link social__link--${name.toLowerCase()}" href="${href}" ${ext} aria-label="${name}">${ico}</a></li>`;
  const footLinks = `<nav class="footer-nav" aria-label="Footer">${[
    ...menu.filter((m) => m[2]),
    ['/', 'Explore', [['/', 'Home'], ['/events/', 'Events'], ['/connect/', 'Connect'], ['/give/', 'Give']]],
  ].map(([href, label, items]) => `<div class="footer-nav__group"><a class="footer-nav__title" href="${href}">${label}</a><ul>${items.map(([h, l]) => `<li><a href="${h}">${l}</a></li>`).join('')}</ul></div>`).join('')}</nav>`;
  const footer = `<footer class="site-footer">${footLinks}<div class="site-footer__inner">
${logo('site-footer__logo', 169, 34, true)}
<address class="site-footer__contact"><ul>
${contact('https://www.google.com/maps/search/?api=1&amp;query=Penuel+Gospel+Church%2C+Himagiri+Nagar%2C+Gandhamguda%2C+Hyderabad+500091', icon.pin, 'Penuel Gospel Church, Himagiri Nagar, Gandhamguda, Hyderabad, Telangana 500091', ' ' + ext)}
${contact('tel:+917095709709', icon.phone, '+91 70957 09709')}
${contact('mailto:info@jgm.church', icon.mail, 'info@jgm.church')}
</ul></address>
<ul class="social" aria-label="Social media">${social('https://www.youtube.com/@jgmpgc', icon.youtube, 'YouTube')}${social('https://www.instagram.com/jgmpgc/', icon.instagram, 'Instagram')}${social('https://www.facebook.com/share/1CjPTy7SgH/', icon.facebook, 'Facebook')}</ul>
</div><p class="site-footer__legal">&copy; <span data-year>${new Date().getFullYear()}</span> Joshua Gummalla Ministries&reg;. All rights reserved.</p></footer>`;

  me.insertAdjacentHTML('beforebegin', me.dataset.part === 'footer' ? footer : header(me.dataset.header === 'site' ? 'site' : 'sub'));
  if (me.dataset.part === 'footer') { reveal(); counters(); extras(); } else stick(me.previousElementSibling);

  /* A gold reading-progress line, a floating social rail and a back-to-top button. */
  function extras() {
    const line = (d) => svg(`<path fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`);
    const rail = [
      ['https://www.youtube.com/@jgmpgc', 'YouTube', icon.youtube],
      ['https://www.instagram.com/jgmpgc/', 'Instagram', icon.instagram.replace(/ig-g/g, 'ig-r')],
      ['https://www.facebook.com/share/1CjPTy7SgH/', 'Facebook', icon.facebook],
    ];
    document.body.insertAdjacentHTML('beforeend', `<div class="scroll-progress" aria-hidden="true"><span></span></div>
<ul class="social-rail" aria-label="Follow us">${rail.map(([h, n, i]) => `<li><a class="social-rail__link social-rail__link--${n.toLowerCase()}" href="${h}" ${ext} aria-label="${n}" data-tip="${n}">${i}</a></li>`).join('')}</ul>
<button class="to-top" type="button" aria-label="Back to top">${line('M12 19V5M5.5 11.5 12 5l6.5 6.5')}</button>`);
    const bar = document.querySelector('.scroll-progress span'), top = document.querySelector('.to-top'), railEl = document.querySelector('.social-rail');
    let ticking = false;
    const paint = () => {
      ticking = false;
      const max = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? Math.min(1, scrollY / max) : 0})`;
      const past = scrollY > innerHeight * 0.6;
      top.classList.toggle('is-shown', past);
      railEl.classList.toggle('is-scrolled', past);
    };
    addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(paint); } }, { passive: true });
    addEventListener('resize', paint);
    top.addEventListener('click', () => scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }));
    // The footer has its own social links, so the rail steps aside there.
    if ('IntersectionObserver' in window) new IntersectionObserver(([e]) => railEl.classList.toggle('is-away', e.isIntersecting)).observe(document.querySelector('.site-footer'));
    paint();
  }

  /* The header stays at the top of the screen while the page scrolls.
     It is moved to the top level of <body> (Safari will not pin a header that
     sits inside the hero), and an empty slot keeps its place in the layout. */
  function stick(h) {
    const slot = document.createElement('div');
    slot.className = 'header-slot';
    h.before(slot);
    const skip = document.querySelector('.skip-link');
    if (skip && skip.parentElement === document.body) skip.after(h); else document.body.prepend(h);
    let stuck = false;
    const open = () => !!h.querySelector('.nav.is-open');
    const measure = () => { if (!stuck && !open()) slot.style.height = `${h.offsetHeight}px`; };
    const update = () => {
      const slotTop = slot.getBoundingClientRect().top + scrollY;
      const want = scrollY > slotTop + 2;
      if (!want) h.style.top = `${slotTop}px`;
      if (want === stuck) return;
      measure();
      h.classList.toggle('is-stuck', want);
      if (want) h.style.removeProperty('top');
      stuck = want;
    };
    measure();
    addEventListener('scroll', update, { passive: true });
    addEventListener('resize', () => { measure(); update(); });
    addEventListener('load', () => { measure(); update(); });
    if (document.fonts) document.fonts.ready.then(() => { measure(); update(); });
    update();
  }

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
