/* JGM Giving enquiry page */
(() => {
  'use strict';

  // Copy buttons for the account number, IFSC code and UPI ID
  const copyStatus = document.querySelector('.give-copy__status');
  document.querySelectorAll('[data-copy]').forEach((button) => {
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = 'Copied';
        button.classList.add('is-done');
        if (copyStatus) copyStatus.textContent = `Copied ${button.dataset.copy}`;
        setTimeout(() => { button.textContent = 'Copy'; button.classList.remove('is-done'); }, 2000);
      } catch {
        if (copyStatus) copyStatus.textContent = 'Please copy it by hand.';
      }
    });
  });

  const toggle = document.querySelector('.nav-toggle');
  const nav = document.getElementById('site-nav');

  if (toggle && nav) {
    const setOpen = (open) => {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open);
    };
    toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape') setOpen(false); });
    nav.addEventListener('click', (event) => { if (event.target.closest('a')) setOpen(false); });
    window.matchMedia('(min-width: 901px)').addEventListener('change', (event) => { if (event.matches) setOpen(false); });
  }

  document.querySelectorAll('.nav__item--dropdown').forEach((item) => {
    const button = item.querySelector('.nav__submenu-toggle');
    if (!button) return;
    const name = item.querySelector(':scope > .nav__link')?.textContent.trim() || 'Navigation';
    const setSubmenuOpen = (open) => {
      item.classList.toggle('is-submenu-open', open);
      button.setAttribute('aria-expanded', String(open));
      button.setAttribute('aria-label', open ? `Hide ${name} submenu` : `Show ${name} submenu`);
    };
    button.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      setSubmenuOpen(!item.classList.contains('is-submenu-open'));
    });
    document.addEventListener('click', (event) => { if (!item.contains(event.target)) setSubmenuOpen(false); });
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape') setSubmenuOpen(false); });
  });

  const year = document.querySelector('[data-year]');
  if (year) year.textContent = new Date().getFullYear();

  const form = document.getElementById('giving-enquiry-form');
  if (!form) return;

  const statusEl = document.getElementById('form-status');
  const submit = form.querySelector('button[type="submit"]');
  const submitLabel = form.querySelector('[data-submit-label]');
  const fields = ['full_name', 'email', 'phone', 'message', 'consent_to_contact'];

  function clearErrors() {
    fields.forEach((name) => {
      const field = form.elements.namedItem(name);
      const error = form.querySelector(`[data-error-for="${name}"]`);
      if (field && field.type !== 'checkbox') field.removeAttribute('aria-invalid');
      if (error) error.textContent = '';
    });
  }

  function showErrors(errors) {
    clearErrors();
    Object.entries(errors || {}).forEach(([name, messages]) => {
      const field = form.elements.namedItem(name);
      const error = form.querySelector(`[data-error-for="${name}"]`);
      if (field && field.type !== 'checkbox') field.setAttribute('aria-invalid', 'true');
      if (error) error.textContent = Array.isArray(messages) ? messages.join(' ') : String(messages);
    });
    if (errors.non_field_errors) statusEl.textContent = errors.non_field_errors.join(' ');
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearErrors();
    statusEl.className = 'give-form-status';
    statusEl.textContent = '';

    const data = new FormData(form);
    if (String(data.get('website') || '').trim()) {
      statusEl.textContent = 'Unable to submit this enquiry. Please try again.';
      statusEl.classList.add('is-error');
      return;
    }

    const payload = {
      full_name: String(data.get('full_name') || '').trim(),
      email: String(data.get('email') || '').trim(),
      phone: String(data.get('phone') || '').trim(),
      message: String(data.get('message') || '').trim(),
      consent_to_contact: data.get('consent_to_contact') === 'on',
      website: String(data.get('website') || '').trim()
    };

    submit.disabled = true;
    submitLabel.textContent = 'Sending…';

    try {
      const response = await fetch(`${window.JGM_CONFIG.API_BASE_URL}/api/giving/enquiries/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(payload)
      });
      const result = await response.json();

      if (!response.ok) {
        showErrors(result.errors || {});
        if (!result.errors || Object.keys(result.errors).length === 0) {
          statusEl.textContent = 'We could not submit your enquiry. Please try again.';
          statusEl.classList.add('is-error');
        }
        return;
      }

      form.reset();
      clearErrors();
      statusEl.textContent = result.message || 'Thank you. Our team will contact you.';
      statusEl.classList.add('is-success');
    } catch (error) {
      statusEl.textContent = 'We could not connect to the server. Please try again later or email info@jgm.church.';
      statusEl.classList.add('is-error');
    } finally {
      submit.disabled = false;
      submitLabel.textContent = 'Send enquiry';
    }
  });
})();
