/* ==========================================================================
   JGM: Highlights & Updates on the homepage
   Loads the latest published items from the backend (/api/updates/).
   ========================================================================== */

(() => {
  'use strict';

  const list = document.querySelector('[data-updates-list]');
  const empty = document.querySelector('[data-updates-empty]');
  const missed = document.querySelector('[data-missed]');
  const missedList = document.querySelector('[data-missed-list]');
  let hasMissed = false;
  let hasUpdates = false;
  const syncEmpty = () => { if (empty) empty.hidden = hasMissed || hasUpdates; };
  const API_BASE_URL = window.JGM_CONFIG && window.JGM_CONFIG.API_BASE_URL;

  if (!list || !API_BASE_URL) return;

  const safeUrl = (url) => {
    try {
      const parsed = new URL(url);
      return parsed.protocol === 'https:' ? parsed.href : '';
    } catch {
      return '';
    }
  };

  const formatDate = (iso) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return '';
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };

  function card(item) {
    const link = safeUrl(item.link_url);
    const image = safeUrl(item.image_url);

    const article = el('article', 'update-card');

    if (image) {
      const media = el(link ? 'a' : 'div', 'update-card__media');
      if (link) {
        media.href = link;
        media.target = '_blank';
        media.rel = 'noopener noreferrer';
        media.setAttribute('aria-label', item.title);
      }

      const img = el('img');
      img.src = image;
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      media.append(img);

      if (item.has_video) media.append(el('span', 'update-card__play'));
      article.append(media);
    }

    const body = el('div', 'update-card__body');

    const meta = el('span', 'update-card__meta');
    if (item.is_pinned) meta.append(el('span', 'is-pinned', 'Pinned · '));
    meta.append(document.createTextNode(
      [item.kind_label, formatDate(item.published_at)].filter(Boolean).join(' · ')
    ));

    body.append(
      meta,
      el('h3', 't-h4 update-card__title', item.title),
      el('p', 'update-card__summary', item.summary)
    );

    if (link) {
      const more = el('a', 'text-link', item.has_video ? 'Watch highlight ↗' : 'Read more ↗');
      more.href = link;
      more.target = '_blank';
      more.rel = 'noopener noreferrer';
      body.append(more);
    }

    article.append(body);

    const li = el('li');
    li.append(article);
    return li;
  }

  async function load() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/updates/`, {
        headers: { Accept: 'application/json' }
      });
      if (!response.ok) throw new Error(`API returned ${response.status}`);

      const data = await response.json();
      const items = (data && data.results) || [];

      list.replaceChildren(...items.map(card));
      hasUpdates = items.length > 0;
    } catch (error) {
      console.error('JGM updates error:', error);
      list.replaceChildren();
    }
    syncEmpty();
  }

  // "Missed a Sunday service?" cards from /api/recent-services/
  const sundayDate = (iso) => {
    const d = new Date(`${iso}T12:00:00+05:30`);
    if (Number.isNaN(d.getTime())) return '';
    return d.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' });
  };

  function serviceCard(video) {
    const link = safeUrl(video.watch_url);
    const image = /^https:\/\/i\.ytimg\.com\//.test(video.thumbnail_url || '') ? video.thumbnail_url : '';
    if (!link) return null;

    const article = el('article', 'update-card update-card--service');
    const media = el('a', 'update-card__media');
    media.href = link;
    media.target = '_blank';
    media.rel = 'noopener noreferrer';
    media.setAttribute('aria-label', `Watch the ${video.name} on YouTube`);
    if (image) {
      const img = el('img');
      img.src = image;
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      media.append(img);
    }
    media.append(el('span', 'update-card__play'));
    article.append(media);

    const body = el('div', 'update-card__body');
    body.append(
      el('span', 'update-card__meta', sundayDate(video.date)),
      el('h4', 't-h4 update-card__title', video.name),
      el('p', 'update-card__summary update-card__summary--clamp', video.title)
    );
    const more = el('a', 'text-link', 'Watch on YouTube ↗');
    more.href = link;
    more.target = '_blank';
    more.rel = 'noopener noreferrer';
    body.append(more);
    article.append(body);

    const li = el('li');
    li.append(article);
    return li;
  }

  async function loadMissed() {
    if (!missed || !missedList) return;
    try {
      const response = await fetch(`${API_BASE_URL}/api/recent-services/`, {
        headers: { Accept: 'application/json' }
      });
      if (!response.ok) throw new Error(`API returned ${response.status}`);
      const data = await response.json();
      const cards = ((data && data.results) || []).map(serviceCard).filter(Boolean);
      missedList.replaceChildren(...cards);
      hasMissed = cards.length > 0;
      missed.hidden = !hasMissed;
    } catch (error) {
      console.error('JGM recent services error:', error);
    }
    syncEmpty();
  }

  /* Turn a list of cards into a horizontal row that moves on by itself.
     It pauses while the reader hovers, focuses or touches it, and stays
     still for people who ask for reduced motion. */
  function carousel(ul) {
    if (!ul || ul.dataset.carousel) return;
    ul.dataset.carousel = '1';
    ul.classList.add('is-carousel');
    ul.setAttribute('tabindex', '0');
    ul.setAttribute('aria-label', 'Scroll sideways for more');
    const nav = el('div', 'carousel-nav');
    const prev = el('button', '', '←'), next = el('button', '', '→');
    prev.type = next.type = 'button';
    prev.setAttribute('aria-label', 'Previous');
    next.setAttribute('aria-label', 'Next');
    nav.append(prev, next);
    ul.after(nav);
    const step = () => (ul.firstElementChild ? ul.firstElementChild.getBoundingClientRect().width + 14 : ul.clientWidth);
    const atEnd = () => ul.scrollLeft + ul.clientWidth >= ul.scrollWidth - 4;
    const go = (dir) => {
      if (dir > 0 && atEnd()) ul.scrollTo({ left: 0 });
      else if (dir < 0 && ul.scrollLeft <= 4) ul.scrollTo({ left: ul.scrollWidth });
      else ul.scrollBy({ left: dir * step() });
    };
    const fits = () => { nav.hidden = ul.scrollWidth <= ul.clientWidth + 4; return !nav.hidden; };
    let paused = false, resumeAt = 0;
    const hold = (ms = 8000) => { resumeAt = Date.now() + ms; };
    prev.addEventListener('click', () => { hold(); go(-1); });
    next.addEventListener('click', () => { hold(); go(1); });
    ul.addEventListener('mouseenter', () => { paused = true; });
    ul.addEventListener('mouseleave', () => { paused = false; });
    ul.addEventListener('focusin', () => { paused = true; });
    ul.addEventListener('focusout', () => { paused = false; });
    ul.addEventListener('touchstart', () => hold(), { passive: true });
    ul.addEventListener('wheel', () => hold(), { passive: true });
    addEventListener('resize', fits);
    fits();
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let visible = true;
    if ('IntersectionObserver' in window) new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(ul);
    setInterval(() => {
      if (paused || !visible || document.hidden || Date.now() < resumeAt || !fits()) return;
      go(1);
    }, 4000);
  }

  load().then(() => { if (hasUpdates) carousel(list); });
  loadMissed().then(() => { if (hasMissed) carousel(missedList); });
})();
