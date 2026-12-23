/* ==========================================================================
   JGM: upcoming events pop-up (homepage)
   When someone opens the site, shows the next published events from
   /api/events/ in a small dialog: poster, date, service times and a link to
   the Events page. Shown once per visit (browser session). Skipped quietly
   if there are no events or the server is slow to answer.
   ========================================================================== */

(() => {
  'use strict';

  const API_BASE_URL = window.JGM_CONFIG && window.JGM_CONFIG.API_BASE_URL;
  const SEEN_KEY = 'jgm-events-popup-seen';
  const MAX_EVENTS = 3;
  const MAX_WAIT_MS = 9000;   // the free server can be asleep: don't pop up late
  const SHOW_DELAY_MS = 1200; // let the page settle first

  if (!API_BASE_URL || typeof HTMLDialogElement === 'undefined') return;
  try {
    if (sessionStorage.getItem(SEEN_KEY)) return;
  } catch { /* storage blocked: still show it */ }

  const tz = { timeZone: 'Asia/Kolkata' };
  const opened = Date.now();

  const safeUrl = (url) => {
    try {
      const parsed = new URL(url, window.location.href);
      return parsed.protocol === 'https:' || parsed.origin === window.location.origin ? parsed.href : '';
    } catch {
      return '';
    }
  };

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };

  function clock(hhmm) {
    const [h, m] = String(hhmm || '').split(':').map(Number);
    if (Number.isNaN(h)) return '';
    return `${h % 12 || 12}:${String(m || 0).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`;
  }

  function whenText(event) {
    const start = new Date(event.event_date);
    const date = start.toLocaleDateString('en-IN', { ...tz, weekday: 'long', day: 'numeric', month: 'long' });
    const services = Array.isArray(event.services) ? event.services : [];
    if (services.length) {
      return `${date} · ${services.map((s) => clock(s.start_time)).join(', ').replace(/, ([^,]*)$/, ' & $1')}`;
    }
    return `${date} · ${start.toLocaleTimeString('en-IN', { ...tz, hour: 'numeric', minute: '2-digit' })}`;
  }

  function slide(event) {
    const item = el('article', 'ev-pop__slide');
    const poster = safeUrl(event.image_url);
    if (poster) {
      const img = el('img', 'ev-pop__poster');
      img.src = poster;
      img.alt = `${event.title} poster`;
      img.decoding = 'async';
      item.append(img);
    }
    const body = el('div', 'ev-pop__body');
    body.append(
      el('h2', 'ev-pop__title', event.title),
      el('p', 'ev-pop__when', whenText(event))
    );
    if (event.location) body.append(el('p', 'ev-pop__where', event.location));
    item.append(body);
    return item;
  }

  function show(events) {
    const dialog = el('dialog', 'ev-pop');
    dialog.setAttribute('aria-label', 'Upcoming events');

    const close = el('button', 'ev-pop__close');
    close.type = 'button';
    close.setAttribute('aria-label', 'Close');
    close.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';

    const label = el('span', 'ev-pop__label', events.length > 1 ? 'Upcoming events' : 'Upcoming event');
    const slides = events.map(slide);
    const track = el('div', 'ev-pop__track');
    track.append(...slides);

    const actions = el('div', 'ev-pop__actions');
    const more = el('a', 'btn btn--light', events.length > 1 ? 'See all events' : 'See event details');
    more.href = '/events/';
    const later = el('button', 'btn btn--outline ev-pop__later', 'Not now');
    later.type = 'button';
    actions.append(more, later);

    let index = 0;
    const nav = el('div', 'ev-pop__nav');
    const count = el('span', 'ev-pop__count');
    const go = (step) => {
      index = (index + step + slides.length) % slides.length;
      slides.forEach((s, i) => { s.hidden = i !== index; });
      count.textContent = `${index + 1} of ${slides.length}`;
    };
    if (slides.length > 1) {
      const prev = el('button', 'ev-pop__arrow', '‹');
      const next = el('button', 'ev-pop__arrow', '›');
      prev.type = next.type = 'button';
      prev.setAttribute('aria-label', 'Previous event');
      next.setAttribute('aria-label', 'Next event');
      prev.addEventListener('click', () => go(-1));
      next.addEventListener('click', () => go(1));
      nav.append(prev, count, next);
    }
    go(0);

    dialog.append(close, label, track);
    if (slides.length > 1) dialog.append(nav);
    dialog.append(actions);
    document.body.append(dialog);

    const shut = () => dialog.close();
    close.addEventListener('click', shut);
    later.addEventListener('click', shut);
    // Click on the dimmed background closes it too.
    dialog.addEventListener('click', (e) => { if (e.target === dialog) shut(); });
    dialog.addEventListener('close', () => dialog.remove());

    dialog.showModal();
    more.focus({ preventScroll: true });
    try { sessionStorage.setItem(SEEN_KEY, '1'); } catch { /* ignore */ }
  }

  async function load() {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), MAX_WAIT_MS);
    try {
      const response = await fetch(`${API_BASE_URL}/api/events/`, {
        headers: { Accept: 'application/json' },
        signal: controller.signal
      });
      if (!response.ok) return;
      const data = await response.json();
      const now = Date.now();
      const events = ((data && data.results) || [])
        .filter((e) => new Date(e.end_date || e.event_date).getTime() > now)
        .slice(0, MAX_EVENTS);
      if (!events.length) return;
      const wait = Math.max(0, SHOW_DELAY_MS - (Date.now() - opened));
      setTimeout(() => show(events), wait);
    } catch {
      /* no pop-up when the server is unavailable */
    } finally {
      clearTimeout(timer);
    }
  }

  load();
})();
