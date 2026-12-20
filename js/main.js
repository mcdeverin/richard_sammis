/* Richard C. Sammis — the scene (fade-in, parallax, panning), the sheets, and the letter form. */
(() => {
  'use strict';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');

  /* --- Scene ------------------------------------------------------------ */
  const scene = document.querySelector('[data-scene]');
  if (scene) {
    const scroller = scene.querySelector('.scene__scroller');
    const layers = [...scene.querySelectorAll('.scene__layer')];
    const focus = parseFloat(scene.dataset.focus || '0.5');

    // Fade each layer in once it has loaded, far to near.
    layers.forEach((img, i) => {
      img.style.setProperty('--delay', `${0.12 + i * 0.22}s`);
      const show = () => img.classList.add('is-loaded');
      if (img.complete && img.naturalWidth) requestAnimationFrame(show);
      else img.addEventListener('load', show, { once: true });
      img.addEventListener('error', show, { once: true });
    });

    // Where the drawing is wider than the window, start on its point of interest.
    const centre = () => {
      const spare = scroller.scrollWidth - scroller.clientWidth;
      if (spare > 0) scroller.scrollLeft = spare * focus;
    };
    centre();
    window.addEventListener('resize', centre, { passive: true });
    layers[layers.length - 1].addEventListener('load', centre, { once: true });

    // Layers drift at different speeds with the pointer, so the drawing has depth.
    if (finePointer.matches && !reduceMotion.matches) {
      let target = 0;
      let current = 0;
      let raf = 0;
      const step = () => {
        current += (target - current) * 0.06;
        layers.forEach((img) => {
          const depth = parseFloat(img.dataset.depth || '0');
          img.style.setProperty('--shift', `${(current * depth).toFixed(2)}px`);
        });
        raf = Math.abs(target - current) > 0.001 ? requestAnimationFrame(step) : 0;
      };
      window.addEventListener('pointermove', (event) => {
        target = (event.clientX / window.innerWidth - 0.5) * -2;
        if (!raf) raf = requestAnimationFrame(step);
      }, { passive: true });
      document.documentElement.addEventListener('pointerleave', () => {
        target = 0;
        if (!raf) raf = requestAnimationFrame(step);
      });
    }
  }

  /* --- Sheets ----------------------------------------------------------- */
  const closeSheet = (sheet) => {
    sheet.close();
    document.documentElement.classList.remove('has-sheet');
  };

  document.querySelectorAll('[data-open]').forEach((trigger) => {
    const sheet = document.getElementById(trigger.dataset.open);
    if (!sheet || typeof sheet.showModal !== 'function') return;
    trigger.addEventListener('click', () => {
      document.documentElement.classList.add('has-sheet');
      sheet.showModal();
      sheet.scrollTop = 0;
    });
  });

  document.querySelectorAll('dialog.sheet').forEach((sheet) => {
    sheet.querySelectorAll('[data-close]').forEach((btn) => btn.addEventListener('click', () => closeSheet(sheet)));
    sheet.addEventListener('close', () => document.documentElement.classList.remove('has-sheet'));
    sheet.addEventListener('click', (event) => {
      if (event.target !== sheet) return;
      const r = sheet.getBoundingClientRect();
      const inside = event.clientX >= r.left && event.clientX <= r.right &&
        event.clientY >= r.top && event.clientY <= r.bottom;
      if (!inside) closeSheet(sheet);
    });
  });

  /* --- Letter form ------------------------------------------------------ */
  const form = document.getElementById('letter-form');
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
      const recheck = () => { if (input.closest('.field').classList.contains('is-invalid')) check(input); };
      input.addEventListener('input', recheck);
      input.addEventListener('change', recheck);
    });

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const invalid = fields.filter((input) => !check(input));
      if (invalid.length) {
        invalid[0].focus();
        say('Please complete the marked fields.', 'error');
        return;
      }
      if (form.elements._gotcha && form.elements._gotcha.value) return;
      const endpoint = form.dataset.endpoint;
      if (!endpoint) {
        say('The letter form isn’t connected yet. Please check back soon.', 'error');
        console.warn('Letter form: set data-endpoint on #letter-form to a form service URL.');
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
        say('Thank you. Your letter is on its way.', 'success');
      } catch (error) {
        say('Your letter could not be sent. Please try again in a moment.', 'error');
      } finally {
        submit.disabled = false;
      }
    });
  }

  const year = document.querySelector('[data-year]');
  if (year) year.textContent = String(new Date().getFullYear());
})();
