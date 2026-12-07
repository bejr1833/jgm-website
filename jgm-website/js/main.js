/* ==========================================================================
   JGM — homepage behaviour
   1. Mobile navigation
   2. Live tracker (countdown to Sunday Service, live status hook)
   3. Footer year
   ========================================================================== */

(() => {
  'use strict';

  /* Turn this on once the /api/live Netlify Function exists (Phase 4). */
  const CONFIG = {
    liveApiEnabled: false,
    liveApiUrl: '/api/live',        // expected JSON: { isLive: boolean, url?: string }
    serviceDay: 0,                  // 0 = Sunday
    serviceDurationMin: 150,        // how long the service counts as "now"
    timeZone: 'Asia/Kolkata'
  };

  /* ---- 1. Mobile navigation ------------------------------------------- */
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.getElementById('site-nav');

  if (toggle && nav) {
    const setOpen = (open) => {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open);
    };
    toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setOpen(false); });
    nav.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
    window.matchMedia('(min-width: 901px)').addEventListener('change', (e) => { if (e.matches) setOpen(false); });
  }

  /* ---- 2. Live tracker ------------------------------------------------ */
  const liveText = document.querySelector('[data-live-text]');
  const liveDot = document.querySelector('[data-live-dot]');
  const timeEl = document.querySelector('[data-service-time]');

  /** Current date/time in the church's time zone, as plain numbers. */
  function nowInZone() {
    const parts = new Intl.DateTimeFormat('en-GB', {
      timeZone: CONFIG.timeZone, weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false
    }).formatToParts(new Date());
    const get = (t) => parts.find((p) => p.type === t)?.value;
    const day = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(get('weekday'));
    return { day, minutes: Number(get('hour')) * 60 + Number(get('minute')) };
  }

  function describeNextService() {
    const [h, m] = (timeEl?.dataset.serviceTime || '10:00').split(':').map(Number);
    const start = h * 60 + m;
    const { day, minutes } = nowInZone();
    let daysAway = (CONFIG.serviceDay - day + 7) % 7;

    if (daysAway === 0) {
      if (minutes >= start && minutes < start + CONFIG.serviceDurationMin) return { text: 'Service in progress', live: true };
      if (minutes >= start + CONFIG.serviceDurationMin) daysAway = 7;
      else {
        const mins = start - minutes;
        return { text: mins < 60 ? `Starts in ${mins} min` : 'Today', live: false };
      }
    }
    if (daysAway === 1) return { text: 'Next tomorrow', live: false };
    return { text: `Next in ${daysAway} days`, live: false };
  }

  function render(state) {
    if (!liveText) return;
    liveText.textContent = state.text;
    // Until the live API is connected the dot pulses as a decorative cue;
    // afterwards it only pulses while a stream or service is actually live.
    liveDot?.classList.toggle('is-offline', CONFIG.liveApiEnabled && !state.live);
  }

  async function updateLive() {
    let state = describeNextService();
    if (CONFIG.liveApiEnabled) {
      try {
        const res = await fetch(CONFIG.liveApiUrl, { headers: { Accept: 'application/json' } });
        if (res.ok) {
          const data = await res.json();
          if (data.isLive) {
            state = { text: 'Live now — watch', live: true };
            document.querySelectorAll('[data-live-link]').forEach((a) => { if (data.url) a.href = data.url; });
          }
        }
      } catch { /* network issue: keep the countdown */ }
    }
    render(state);
  }

  updateLive();
  setInterval(updateLive, 60 * 1000);

  /* ---- 3. Footer year ------------------------------------------------- */
  const year = document.querySelector('[data-year]');
  if (year) year.textContent = String(new Date().getFullYear());
})();
