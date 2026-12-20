/* Richard C. Sammis — site behaviour: header, scroll spy, reveals, excerpt drawers, contact form. */
(() => {
  'use strict';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  /* --- Header hairline once the page moves ------------------------------ */
  const header = document.querySelector('[data-header]');
  const updateHeader = () => header.classList.toggle('is-scrolled', window.scrollY > 8);

  /* --- Active navigation underline -------------------------------------- */
  const navLinks = [...document.querySelectorAll('[data-nav]')];
  const sections = navLinks
    .map((link) => document.getElementById(link.dataset.nav))
    .filter(Boolean);
  let lockedId = null;
  let lockTimer = 0;

  const setActive = (id) => {
    navLinks.forEach((link) => {
      const on = link.dataset.nav === id;
      link.classList.toggle('is-active', on);
      if (on) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
  };

  const currentSection = () => {
    const doc = document.documentElement;
    if (window.innerHeight + window.scrollY >= doc.scrollHeight - 4) {
      return sections[sections.length - 1].id;
    }
    const line = window.innerHeight * 0.4;
    let id = null;
    for (const section of sections) {
      if (section.getBoundingClientRect().top <= line) id = section.id;
    }
    return id;
  };

  const updateSpy = () => {
    if (lockedId) return;
    setActive(currentSection());
  };

  const releaseLock = () => {
    lockedId = null;
    clearTimeout(lockTimer);
    updateSpy();
  };

  // A clicked item stays underlined while the page glides past other sections.
  navLinks.forEach((link) => {
    link.addEventListener('click', () => {
      lockedId = link.dataset.nav;
      setActive(lockedId);
      clearTimeout(lockTimer);
      lockTimer = setTimeout(releaseLock, 1600);
    });
  });
  if ('onscrollend' in window) window.addEventListener('scrollend', () => lockedId && releaseLock());

  let ticking = false;
  window.addEventListener('scroll', () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      updateHeader();
      updateSpy();
      ticking = false;
    });
  }, { passive: true });
  window.addEventListener('resize', updateSpy, { passive: true });
  updateHeader();
  updateSpy();

  /* --- Slow fade-in reveals --------------------------------------------- */
  const revealables = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduceMotion.matches) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    revealables.forEach((el) => io.observe(el));
  } else {
    revealables.forEach((el) => el.classList.add('is-visible'));
  }

  /* --- Excerpt drawers -------------------------------------------------- */
  const closeDrawer = (dialog) => {
    if (!dialog.open || dialog.dataset.closing) return;
    dialog.dataset.closing = 'true';
    dialog.classList.remove('is-open');
    const finish = () => {
      delete dialog.dataset.closing;
      dialog.close();
      document.documentElement.classList.remove('has-drawer');
    };
    if (reduceMotion.matches) finish();
    else setTimeout(finish, 650);
  };

  const openDrawer = (dialog) => {
    if (typeof dialog.showModal !== 'function') return;
    document.documentElement.classList.add('has-drawer');
    dialog.showModal();
    dialog.scrollTop = 0;
    requestAnimationFrame(() => requestAnimationFrame(() => dialog.classList.add('is-open')));
  };

  document.querySelectorAll('[data-excerpt]').forEach((trigger) => {
    const dialog = document.getElementById(trigger.dataset.excerpt);
    if (!dialog) return;
    trigger.addEventListener('click', () => openDrawer(dialog));
  });

  document.querySelectorAll('dialog.drawer').forEach((dialog) => {
    dialog.querySelectorAll('[data-close]').forEach((btn) => {
      btn.addEventListener('click', () => closeDrawer(dialog));
    });
    // Escape: animate out instead of snapping shut
    dialog.addEventListener('cancel', (event) => {
      event.preventDefault();
      closeDrawer(dialog);
    });
    // A click on the dimmed page beside the drawer closes it
    dialog.addEventListener('click', (event) => {
      if (event.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      const inside = event.clientX >= r.left && event.clientX <= r.right &&
        event.clientY >= r.top && event.clientY <= r.bottom;
      if (!inside) closeDrawer(dialog);
    });
  });

  /* --- Contact form ----------------------------------------------------- */
  const form = document.getElementById('contact-form');
  if (form) {
    const status = form.querySelector('.form__status');
    const submit = form.querySelector('button[type="submit"]');
    const fields = [...form.querySelectorAll('[required]')];

    const say = (message, tone) => {
      status.textContent = message;
      status.classList.toggle('is-success', tone === 'success');
      status.classList.toggle('is-error', tone === 'error');
    };

    const check = (input) => {
      const valid = input.checkValidity() && input.value.trim() !== '';
      input.closest('.field').classList.toggle('is-invalid', !valid);
      input.setAttribute('aria-invalid', String(!valid));
      return valid;
    };

    fields.forEach((input) => {
      const recheck = () => {
        if (input.closest('.field').classList.contains('is-invalid')) check(input);
      };
      input.addEventListener('input', recheck);
      input.addEventListener('change', recheck);
    });

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const invalid = fields.filter((input) => !check(input));
      if (invalid.length) {
        invalid[0].focus();
        say('Please complete the highlighted fields.', 'error');
        return;
      }
      if (form.elements._gotcha && form.elements._gotcha.value) return;

      const endpoint = form.dataset.endpoint;
      if (!endpoint) {
        say('The inquiry form isn’t connected yet. Please check back soon.', 'error');
        console.warn('Contact form: set data-endpoint on #contact-form to a form service URL.');
        return;
      }

      submit.disabled = true;
      say('Sending…');
      try {
        const response = await fetch(endpoint, {
          method: 'POST',
          body: new FormData(form),
          headers: { Accept: 'application/json' },
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        form.reset();
        say('Thank you. Your note has been received, and a reply will follow.', 'success');
      } catch (error) {
        say('Your message could not be sent. Please try again in a moment.', 'error');
      } finally {
        submit.disabled = false;
      }
    });
  }

  /* --- Footer year ------------------------------------------------------ */
  const year = document.querySelector('[data-year]');
  if (year) year.textContent = String(new Date().getFullYear());
})();
