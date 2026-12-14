/* ==========================================================================
   JGM — Homepage behaviour
   1. Mobile navigation
   2. Dynamic Sunday Stream Tracker
   3. Footer year
   ========================================================================== */

(() => {
  'use strict';

  /* ---- 1. Mobile navigation ------------------------------------------- */

  const toggle = document.querySelector('.nav-toggle');
  const nav = document.getElementById('site-nav');

  if (toggle && nav) {
    const setOpen = (open) => {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open);
    };

    toggle.addEventListener('click', () => {
      setOpen(toggle.getAttribute('aria-expanded') !== 'true');
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') setOpen(false);
    });

    nav.addEventListener('click', (event) => {
      if (event.target.closest('a')) setOpen(false);
    });

    window.matchMedia('(min-width: 901px)').addEventListener('change', (event) => {
      if (event.matches) setOpen(false);
    });
  }

  /* ---- 1B. Ministries dropdown ---------------------------------------- */

  const ministryDropdowns = document.querySelectorAll('.nav__item--dropdown');

  ministryDropdowns.forEach((item) => {
    const button = item.querySelector('.nav__submenu-toggle');

    if (!button) return;

    const menuName = item.querySelector(':scope > .nav__link')?.textContent.trim() || 'Navigation';

    const setSubmenuOpen = (open) => {
      item.classList.toggle('is-submenu-open', open);
      button.setAttribute('aria-expanded', String(open));
      button.setAttribute(
        'aria-label',
        open ? `Hide ${menuName} submenu` : `Show ${menuName} submenu`
      );
    };

    button.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      setSubmenuOpen(!item.classList.contains('is-submenu-open'));
    });

    item.querySelectorAll('.nav__submenu a').forEach((link) => {
      link.addEventListener('click', () => setSubmenuOpen(false));
    });

    document.addEventListener('click', (event) => {
      if (!item.contains(event.target)) setSubmenuOpen(false);
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') setSubmenuOpen(false);
    });

    window.matchMedia('(min-width: 901px)').addEventListener('change', () => {
      setSubmenuOpen(false);
    });
  });
  /* ---- 2. Dynamic Sunday Stream Tracker ------------------------------- */

  const LIVE_API_URL = `${window.JGM_CONFIG.API_BASE_URL}/api/live-tracker/`;

  const liveText = document.querySelector('[data-live-text]');
  const liveDot = document.querySelector('[data-live-dot]');
  const timeEl = document.querySelector('[data-service-time]');
  const liveLink = document.querySelector('[data-live-link]');

  let countdownInterval = null;
  let currentStartTime = null;

  function setStatus(message, isLive = false) {
    if (liveText) liveText.textContent = message;

    if (liveDot) {
      liveDot.classList.toggle('is-offline', !isLive);
    }
  }

  function showStreamLink(url, label) {
    if (!liveLink || !url) {
      hideStreamLink();
      return;
    }

    liveLink.href = url;
    liveLink.target = '_blank';
    liveLink.rel = 'noopener noreferrer';
    liveLink.textContent = label;
    liveLink.hidden = false;

    const actions = liveLink.closest('.hero__actions');

    if (actions) actions.hidden = false;
  }

  function hideStreamLink() {
    if (liveLink) {
      liveLink.hidden = true;
      liveLink.removeAttribute('href');
    }
  }

  function stopCountdown() {
    if (countdownInterval) {
      clearInterval(countdownInterval);
      countdownInterval = null;
    }
  }

  function renderCountdown(targetDate) {
    if (!liveText) return;

    stopCountdown();

    const update = () => {
      const difference = targetDate.getTime() - Date.now();

      if (difference <= 0) {
        liveText.textContent = 'Stream is starting — checking live status...';
        return;
      }

      const days = Math.floor(difference / 86400000);
      const hours = Math.floor((difference % 86400000) / 3600000);
      const minutes = Math.floor((difference % 3600000) / 60000);
      const seconds = Math.floor((difference % 60000) / 1000);

      const parts = [];

      if (days > 0) parts.push(`${days}d`);
      if (hours > 0 || days > 0) parts.push(`${hours}h`);

      parts.push(`${minutes}m`, `${seconds}s`);

      liveText.textContent = `Stream starts in ${parts.join(' ')}`;
    };

    update();
    countdownInterval = setInterval(update, 1000);
  }

  function renderLive(data) {
    stopCountdown();
    currentStartTime = null;

    const services = data.live_services || [];
    const names = services.map(service => service.name);

    setStatus(`STREAM IS LIVE NOW — ${names.join(', ')}`, true);

    const serviceWithUrl = services.find(service => service.stream_url);

    if (serviceWithUrl) {
      showStreamLink(serviceWithUrl.stream_url, 'Join Live Stream');
    } else {
      hideStreamLink();
    }

    if (timeEl && data.current_service) {
      timeEl.textContent = data.current_service.start_time;
    }
  }

  function renderUpcoming(data) {
    const service = data.next_service;

    if (!service) {
      stopCountdown();
      setStatus('Service schedule unavailable');
      hideStreamLink();
      return;
    }

    if (timeEl) timeEl.textContent = service.start_time;

    if (service.stream_url) {
      showStreamLink(service.stream_url, 'Open Scheduled Stream');
    } else {
      hideStreamLink();
    }

    const nextStart = new Date(service.starts_at);

    if (Number.isNaN(nextStart.getTime())) {
      stopCountdown();
      setStatus('Next service scheduled');
      return;
    }

    if (
      !currentStartTime ||
      currentStartTime.getTime() !== nextStart.getTime()
    ) {
      currentStartTime = nextStart;
      renderCountdown(nextStart);
    }
  }

  function renderEnded(data) {
    stopCountdown();
    currentStartTime = null;
    hideStreamLink();

    const name = data.ended_service?.name;

    setStatus(
      name
        ? `STREAM ENDED — ${name}. WAIT FOR UPDATES.`
        : 'STREAM ENDED — WAIT FOR UPDATES.'
    );
  }

  async function updateLiveTracker() {
    try {
      const response = await fetch(LIVE_API_URL, {
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      });

      if (!response.ok) {
        throw new Error(`API returned ${response.status}`);
      }

      const data = await response.json();

      if (!data.success) {
        throw new Error('Invalid live tracker response');
      }

      switch (data.status) {
        case 'live':
          renderLive(data);
          break;

        case 'upcoming':
          renderUpcoming(data);
          break;

        case 'ended':
          renderEnded(data);
          break;

        default:
          stopCountdown();
          hideStreamLink();
          setStatus('Live status temporarily unavailable');
      }

    } catch (error) {
      console.error('JGM Stream Tracker error:', error);
      stopCountdown();
      hideStreamLink();
      setStatus('Live status temporarily unavailable');
    }
  }

  updateLiveTracker();
  setInterval(updateLiveTracker, 15000);

  /* ---- 3. Footer year ------------------------------------------------- */

  const year = document.querySelector('[data-year]');

  if (year) {
    year.textContent = String(new Date().getFullYear());
  }

})();
