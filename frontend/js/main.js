/* ==========================================================================
   JGM — Homepage behaviour
   1. Mobile navigation
   2. Sunday live stream (tracker, player, schedule)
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
  /* ---- 2. Sunday live stream: tracker, player and schedule ------------- */

  const API_BASE_URL = window.JGM_CONFIG && window.JGM_CONFIG.API_BASE_URL;

  const liveText = document.querySelector('[data-live-text]');
  const liveDot = document.querySelector('[data-live-dot]');
  const liveLink = document.querySelector('[data-live-link]');

  const frame = document.querySelector('[data-live-frame]');
  const placeholder = document.querySelector('[data-live-placeholder]');
  const badge = document.querySelector('[data-live-badge]');
  const badgeDot = document.querySelector('[data-live-badge-dot]');
  const badgeText = document.querySelector('[data-live-badge-text]');
  const headline = document.querySelector('[data-live-headline]');
  const countdownEl = document.querySelector('[data-live-countdown]');
  const scheduleEl = document.querySelector('[data-live-schedule]');
  const youtubeBtn = document.querySelector('[data-live-youtube]');
  const subscribeBtn = document.querySelector('[data-live-subscribe]');

  const hasTracker = liveText || frame;

  let countdownInterval = null;
  let currentStartTime = null;
  let currentEmbed = '';

  // Only allow https links coming from the API into href/src attributes.
  const safeUrl = (url) => {
    try {
      const parsed = new URL(url);
      return parsed.protocol === 'https:' ? parsed.href : '';
    } catch {
      return '';
    }
  };

  // "18:00" -> "6:00 PM"
  const formatTime = (hhmm) => {
    const [h, m] = String(hhmm).split(':').map(Number);
    if (Number.isNaN(h)) return hhmm;
    const suffix = h >= 12 ? 'PM' : 'AM';
    const hour = h % 12 || 12;
    return `${hour}:${String(m || 0).padStart(2, '0')} ${suffix}`;
  };

  function setButton(button, url) {
    if (!button) return;
    const href = safeUrl(url);
    button.hidden = !href;
    if (href) button.href = href;
  }

  function setStatus(message, isLive = false) {
    if (liveText) liveText.textContent = message;
    if (liveDot) liveDot.classList.toggle('is-offline', !isLive);

    if (badge) badge.classList.toggle('is-live', isLive);
    if (badgeDot) badgeDot.classList.toggle('is-offline', !isLive);
    if (badgeText) badgeText.textContent = isLive ? 'Live now' : 'Offline';

    // The hero "Watch live" button appears only while we are live.
    if (liveLink) {
      const actions = liveLink.closest('.hero__actions');
      if (actions) actions.hidden = !isLive;
    }
  }

  function setPlayer(embedUrl) {
    if (!frame) return;
    const url = safeUrl(embedUrl);

    if (url) {
      if (url !== currentEmbed) {
        frame.src = url;
        currentEmbed = url;
      }
      frame.hidden = false;
      if (placeholder) placeholder.hidden = true;
    } else {
      if (currentEmbed) {
        frame.removeAttribute('src');
        currentEmbed = '';
      }
      frame.hidden = true;
      if (placeholder) placeholder.hidden = false;
    }
  }

  function renderSchedule(schedule, liveNames = [], nextName = null) {
    if (!scheduleEl || !Array.isArray(schedule) || schedule.length === 0) return;

    scheduleEl.replaceChildren(...schedule.map((service) => {
      const li = document.createElement('li');
      li.className = 'live__slot';

      const time = document.createElement('span');
      time.className = 'live__slot-time';
      time.textContent = formatTime(service.start_time);

      const name = document.createElement('span');
      name.className = 'live__slot-name';
      name.textContent = service.name;

      li.append(time, name);

      let tag = '';
      if (liveNames.includes(service.name)) {
        li.classList.add('is-live');
        tag = 'Live now';
      } else if (service.name === nextName) {
        li.classList.add('is-next');
        tag = 'Up next';
      } else if (service.is_streamed === false) {
        li.classList.add('is-offline-only');
        tag = 'In person only';
      }

      if (tag) {
        const tagEl = document.createElement('span');
        tagEl.className = 'live__slot-tag';
        tagEl.textContent = tag;
        li.append(tagEl);
      }

      return li;
    }));
  }

  function stopCountdown() {
    if (countdownInterval) {
      clearInterval(countdownInterval);
      countdownInterval = null;
    }
  }

  function setCountdownText(text) {
    if (liveText) liveText.textContent = text;
    if (countdownEl) countdownEl.textContent = text;
  }

  function renderCountdown(targetDate) {
    stopCountdown();

    const update = () => {
      const difference = targetDate.getTime() - Date.now();

      if (difference <= 0) {
        setCountdownText('Stream is starting, checking live status...');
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

      setCountdownText(`Stream starts in ${parts.join(' ')}`);
    };

    update();
    countdownInterval = setInterval(update, 1000);
  }

  function renderNext(service, headlineText) {
    if (headline) headline.textContent = headlineText;

    if (!service) {
      stopCountdown();
      currentStartTime = null;
      setCountdownText('Next service scheduled');
      return;
    }

    const nextStart = new Date(service.starts_at);

    if (Number.isNaN(nextStart.getTime())) {
      stopCountdown();
      currentStartTime = null;
      setCountdownText(`Next: ${service.name}, ${formatTime(service.start_time)}`);
      return;
    }

    if (!currentStartTime || currentStartTime.getTime() !== nextStart.getTime()) {
      currentStartTime = nextStart;
      renderCountdown(nextStart);
    }
  }

  function render(data) {
    const youtube = data.youtube || {};
    setButton(subscribeBtn, youtube.channel_url);

    if (data.status === 'live') {
      stopCountdown();
      currentStartTime = null;

      const services = data.live_services || [];
      const names = services.map((service) => service.name);
      const current = data.current_service || services[0] || {};

      setStatus(`STREAM IS LIVE NOW: ${names.join(', ')}`, true);
      if (headline) headline.textContent = `${current.name || 'Sunday service'} is live`;
      if (countdownEl) countdownEl.textContent = 'Starting any moment. Open it in YouTube if the player is blank.';

      setPlayer(current.embed_url || youtube.live_embed_url);
      setButton(youtubeBtn, current.stream_url || youtube.channel_url);
      renderSchedule(data.schedule, names);
      return;
    }

    setPlayer('');
    setButton(youtubeBtn, '');

    if (data.status === 'upcoming' || data.status === 'ended') {
      const next = data.next_service;
      setStatus('Next Sunday');

      if (data.status === 'ended') {
        renderNext(next, "Today's services have ended");
        if (liveText) {
          const name = data.ended_service && data.ended_service.name;
          stopCountdown();
          currentStartTime = null;
          liveText.textContent = name
            ? `STREAM ENDED: ${name}. SEE YOU NEXT SUNDAY.`
            : 'STREAM ENDED. SEE YOU NEXT SUNDAY.';
          if (countdownEl && next) {
            countdownEl.textContent = `Next: ${next.name}, Sunday ${formatTime(next.start_time)}`;
          }
        }
      } else {
        renderNext(next, next ? `Next: ${next.name}` : 'Next Sunday');
      }

      renderSchedule(data.schedule, [], next && next.name);
      return;
    }

    stopCountdown();
    currentStartTime = null;
    setStatus('Live status temporarily unavailable');
    if (headline) headline.textContent = 'Sunday services';
    if (countdownEl) countdownEl.textContent = '';
    renderSchedule(data.schedule);
  }

  async function updateLiveTracker() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/live-tracker/`, {
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      });

      if (!response.ok) throw new Error(`API returned ${response.status}`);

      const data = await response.json();
      if (!data.success) throw new Error('Invalid live tracker response');

      render(data);
    } catch (error) {
      console.error('JGM Stream Tracker error:', error);
      stopCountdown();
      currentStartTime = null;
      setPlayer('');
      setStatus('Live status temporarily unavailable');
      if (headline) headline.textContent = 'Sunday services';
      if (countdownEl) countdownEl.textContent = '';
    }
  }

  if (hasTracker && API_BASE_URL) {
    updateLiveTracker();
    setInterval(updateLiveTracker, 30000);
  }

  /* ---- 3. Footer year ------------------------------------------------- */

  const year = document.querySelector('[data-year]');

  if (year) {
    year.textContent = String(new Date().getFullYear());
  }

})();
