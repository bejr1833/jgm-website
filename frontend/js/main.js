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
  /* ---- 2. Live stream: follows what is live or scheduled on YouTube ---- */

  const API_BASE_URL = window.JGM_CONFIG && window.JGM_CONFIG.API_BASE_URL;

  const liveText = document.querySelector('[data-live-text]');
  const liveDot = document.querySelector('[data-live-dot]');
  const liveLink = document.querySelector('[data-live-link]');

  const frame = document.querySelector('[data-live-frame]');
  const placeholder = document.querySelector('[data-live-placeholder]');
  const thumb = document.querySelector('[data-live-thumb]');
  const badge = document.querySelector('[data-live-badge]');
  const badgeDot = document.querySelector('[data-live-badge-dot]');
  const badgeText = document.querySelector('[data-live-badge-text]');
  const headline = document.querySelector('[data-live-headline]');
  const countdownEl = document.querySelector('[data-live-countdown]');
  const upcomingEl = document.querySelector('[data-live-upcoming]');
  const descEl = document.querySelector('[data-live-desc]');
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

  function setButton(button, url, label) {
    if (!button) return;
    const href = safeUrl(url);
    button.hidden = !href;
    if (href) button.href = href;
    if (label) button.textContent = label;
  }

  // YouTube thumbnail behind the countdown (scheduled stream or last service)
  function setThumb(url, alt = '') {
    if (!thumb) return;
    const src = /^https:\/\/i\.ytimg\.com\//.test(url || '') ? safeUrl(url) : '';
    thumb.hidden = !src;
    if (src && thumb.src !== src) thumb.src = src;
    if (!src) thumb.removeAttribute('src');
    thumb.alt = src ? alt : '';
    if (placeholder) placeholder.classList.toggle('has-thumb', Boolean(src));
  }

  function setStatus(message, isLive = false, label = '') {
    if (liveText) liveText.textContent = message;
    if (liveDot) liveDot.classList.toggle('is-offline', !isLive);

    if (badge) badge.classList.toggle('is-live', isLive);
    if (badgeDot) badgeDot.classList.toggle('is-offline', !isLive);
    if (badgeText) badgeText.textContent = label || (isLive ? 'Live now' : 'Offline');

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

  const IST = { timeZone: 'Asia/Kolkata' };

  // Scheduled streams on YouTube, soonest first: day, time and name.
  function renderUpcoming(items) {
    if (!upcomingEl) return;
    const list = (Array.isArray(items) ? items : []).filter((item) => item.starts_at).slice(0, 4);
    upcomingEl.hidden = list.length === 0;
    upcomingEl.replaceChildren(...list.map((item, i) => {
      const start = new Date(item.starts_at);
      const li = document.createElement('li');
      li.className = 'live__slot';
      if (i === 0) li.classList.add('is-next');

      const when = document.createElement('span');
      when.className = 'live__slot-time';
      when.textContent = start.toLocaleString('en-IN', { ...IST, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

      const name = document.createElement('a');
      name.className = 'live__slot-name';
      name.textContent = item.name;
      const href = safeUrl(item.stream_url);
      if (href) {
        name.href = href;
        name.target = '_blank';
        name.rel = 'noopener noreferrer';
      }

      li.append(when, name);
      if (i === 0) {
        const tag = document.createElement('span');
        tag.className = 'live__slot-tag';
        tag.textContent = 'Up next';
        li.append(tag);
      }
      return li;
    }));
  }

  function setDesc(text) {
    if (descEl) descEl.textContent = text;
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

  function renderNext(service) {
    if (headline) headline.textContent = service.name;
    const start = new Date(service.starts_at);
    if (Number.isNaN(start.getTime())) {
      stopCountdown();
      currentStartTime = null;
      setCountdownText('Scheduled on YouTube');
      return;
    }
    if (!currentStartTime || currentStartTime.getTime() !== start.getTime()) {
      currentStartTime = start;
      renderCountdown(start);
    }
  }

  function render(data) {
    const youtube = data.youtube || {};
    setButton(subscribeBtn, youtube.channel_url);
    renderUpcoming(data.upcoming);

    if (data.status === 'live') {
      stopCountdown();
      currentStartTime = null;
      const current = data.current_service || (data.live_services || [])[0] || {};

      setStatus(`STREAM IS LIVE NOW: ${current.name || ''}`, true);
      setDesc(`We're live on YouTube right now${current.name ? `: ${current.name}` : ''}. Watch it here, or open it in YouTube.`);
      if (headline) headline.textContent = current.name || 'We are live now';
      if (countdownEl) countdownEl.textContent = 'Streaming live now on our YouTube channel.';

      setThumb('');
      setPlayer(current.embed_url || youtube.live_embed_url);
      setButton(youtubeBtn, current.stream_url || youtube.channel_url, 'Open in YouTube');
      return;
    }

    setPlayer('');
    const next = data.next_service;
    const last = data.last_service_video;

    if (data.status === 'upcoming' && next) {
      setStatus(`NEXT STREAM: ${next.name}`, false, 'Scheduled');
      setDesc('Scheduled on our YouTube channel. The stream plays right here when it starts.');
      setThumb(next.thumbnail_url, next.video_title || next.name);
      setButton(youtubeBtn, next.stream_url, 'Get a reminder on YouTube');
      renderNext(next);
      return;
    }

    // Nothing live or scheduled on YouTube.
    stopCountdown();
    currentStartTime = null;
    setStatus('Offline');
    setDesc('Nothing is scheduled on YouTube right now. When we go live, the stream plays right here.');
    if (headline) headline.textContent = 'No stream scheduled';
    if (last && last.watch_url) {
      setThumb(last.thumbnail_url, last.title || last.name);
      setCountdownText(`Last stream: ${last.name}`);
      setButton(youtubeBtn, last.watch_url, 'Watch the last stream');
    } else {
      setThumb('');
      setCountdownText('Subscribe on YouTube to hear when we go live.');
      setButton(youtubeBtn, '');
    }
  }

  // A stream pinned in config.js (special events), shown until its end time.
  function pinnedLive(now = new Date()) {
    const pin = window.JGM_CONFIG && window.JGM_CONFIG.LIVE_NOW;
    if (!pin || !pin.url || !(new Date(pin.until) > now)) return null;
    const match = /(?:youtu\.be\/|[?&]v=|\/(?:live|embed|shorts)\/)([A-Za-z0-9_-]{11})/.exec(pin.url);
    if (!match) return null;
    const item = {
      name: pin.title || 'We are live now',
      stream_url: `https://www.youtube.com/watch?v=${match[1]}`,
      embed_url: `https://www.youtube-nocookie.com/embed/${match[1]}?rel=0&modestbranding=1&autoplay=1&mute=1`,
      is_special: true
    };
    return { success: true, status: 'live', live_services: [item], current_service: item };
  }

  function show(data) {
    const pinned = pinnedLive();
    if (pinned) {
      pinned.schedule = data && data.schedule;
      pinned.youtube = (data && data.youtube) || { channel_url: 'https://www.youtube.com/@jgmpgc' };
      render(pinned);
    } else if (data) {
      render(data);
    } else {
      showFallback();
    }
  }

  let hasLiveData = false;
  let retryTimer = null;
  let retryDelay = 4000;

  // While the API wakes up (Render's free plan sleeps when idle).
  function showFallback() {
    setPlayer('');
    setButton(youtubeBtn, '');
    stopCountdown();
    currentStartTime = null;
    setStatus('Checking YouTube...');
    if (headline) headline.textContent = 'Checking YouTube';
    setCountdownText('Looking for live and scheduled streams...');
  }

  async function updateLiveTracker() {
    clearTimeout(retryTimer);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(`${API_BASE_URL}/api/live-tracker/`, {
        headers: { Accept: 'application/json' },
        cache: 'no-store',
        signal: controller.signal
      });

      if (!response.ok) throw new Error(`API returned ${response.status}`);

      const data = await response.json();
      if (!data.success) throw new Error('Invalid live tracker response');

      hasLiveData = true;
      retryDelay = 4000;
      show(data);
    } catch (error) {
      // Keep what is on screen if we already had real data; otherwise
      // show the local schedule. Retry sooner while the server wakes up.
      if (!hasLiveData) show(null);
      retryTimer = setTimeout(updateLiveTracker, retryDelay);
      retryDelay = Math.min(retryDelay * 2, 30000);
    } finally {
      clearTimeout(timeout);
    }
  }

  if (hasTracker && API_BASE_URL) {
    show(null); // pinned stream (or the local schedule) at once, before the API answers
    updateLiveTracker();
    setInterval(updateLiveTracker, 30000);
  }

  /* ---- 3. Footer year ------------------------------------------------- */

  const year = document.querySelector('[data-year]');

  if (year) {
    year.textContent = String(new Date().getFullYear());
  }

})();
