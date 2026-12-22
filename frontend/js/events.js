/* ==========================================================================
   JGM: Events page
   Shows published upcoming events from the backend (/api/events/).
   With none, the "we'll announce upcoming events here" notice stays visible.
   ========================================================================== */

(() => {
  'use strict';

  const list = document.querySelector('[data-events-list]');
  const notice = document.querySelector('[data-events-empty]');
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

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };

  const tz = { timeZone: 'Asia/Kolkata' };

  function when(startIso, endIso) {
    const start = new Date(startIso);
    const date = start.toLocaleDateString('en-IN', { ...tz, weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
    const time = start.toLocaleTimeString('en-IN', { ...tz, hour: 'numeric', minute: '2-digit' });
    let text = `${date} · ${time}`;

    if (endIso) {
      const end = new Date(endIso);
      const sameDay = end.toDateString() === start.toDateString();
      text += sameDay
        ? ` to ${end.toLocaleTimeString('en-IN', { ...tz, hour: 'numeric', minute: '2-digit' })}`
        : ` to ${end.toLocaleDateString('en-IN', { ...tz, day: 'numeric', month: 'long' })}`;
    }
    return text;
  }

  // "18:30" -> "6:30 pm"
  function clock(hhmm) {
    const [h, m] = String(hhmm || '').split(':').map(Number);
    if (Number.isNaN(h)) return '';
    return `${h % 12 || 12}:${String(m || 0).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`;
  }

  // A Date as "HH:MM" in India time.
  function istClock(date) {
    return date.toLocaleTimeString('en-GB', { ...tz, hour: '2-digit', minute: '2-digit', hour12: false });
  }

  function card(event) {
    const start = new Date(event.event_date);
    const li = el('li');
    const article = el('article', 'event-card');

    const date = el('div', 'event-card__date');
    date.append(
      el('span', 'event-card__day', start.toLocaleDateString('en-IN', { ...tz, day: 'numeric' })),
      el('span', 'event-card__month', start.toLocaleDateString('en-IN', { ...tz, month: 'short' }))
    );

    const services = Array.isArray(event.services) ? event.services : [];
    const dateOnly = start.toLocaleDateString('en-IN', { ...tz, weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
    const end = event.end_date ? new Date(event.end_date) : null;
    const sameDay = end && end.toLocaleDateString('en-IN', tz) === start.toLocaleDateString('en-IN', tz);
    // A one-day event without listed services still gets its time in a box.
    const times = services.length ? services : (end && !sameDay ? [] : [{
      name: 'Time',
      start_time: istClock(start),
      end_time: sameDay ? istClock(end) : null
    }]);
    const whenText = times.length ? dateOnly : when(event.event_date, event.end_date);

    const body = el('div');
    body.append(
      el('h2', 't-h4 event-card__title', event.title),
      el('p', 'event-card__when', [whenText, event.location].filter(Boolean).join(' · '))
    );

    // More than one service: each with its own time, e.g. First service 7:30 am.
    if (times.length) {
      const ul = el('ul', 'event-card__services');
      times.forEach((service, i) => {
        const item = el('li', 'event-card__service');
        const time = clock(service.start_time) + (service.end_time ? ` to ${clock(service.end_time)}` : '');
        item.append(
          el('span', 'event-card__service-name', service.name || `Service ${i + 1}`),
          el('strong', 'event-card__service-time', time)
        );
        ul.append(item);
      });
      body.append(ul);
    }
    if (event.description) body.append(el('p', 'event-card__desc', event.description));

    const register = safeUrl(event.registration_url);
    if (register) {
      const button = el('a', 'btn btn--light', 'Register');
      button.href = register;
      button.target = '_blank';
      button.rel = 'noopener noreferrer';
      body.append(button);
    }

    const posterUrl = safeUrl(event.image_url);
    if (posterUrl) {
      // Poster on the left, opens full size in a new tab.
      const link = el('a', 'event-card__poster');
      link.href = posterUrl;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.setAttribute('aria-label', `${event.title} poster (opens full size)`);
      const img = el('img');
      img.src = posterUrl;
      img.alt = `${event.title} poster`;
      img.loading = 'lazy';
      img.decoding = 'async';
      link.append(img);

      const main = el('div', 'event-card__main');
      main.append(date, body);
      article.classList.add('event-card--poster');
      article.append(link, main);
    } else {
      article.append(date, body);
    }
    li.append(article);
    return li;
  }

  async function load() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/events/`, {
        headers: { Accept: 'application/json' }
      });
      if (!response.ok) throw new Error(`API returned ${response.status}`);

      const data = await response.json();
      const events = (data && data.results) || [];

      list.replaceChildren(...events.map(card));
      if (notice) notice.hidden = events.length > 0;
    } catch (error) {
      console.error('JGM events error:', error);
      if (notice) notice.hidden = false;
    }
  }

  load();
})();
