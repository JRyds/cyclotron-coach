// Figure pop-out (JP 11 Dec): a link with data-pop opens its page as a pop-out over the page you are on, as v1's
// calendar pop-up did (v1 calendar.js, rewritten for v2). It closes on a tap outside it, the close button, Esc, or
// the browser's or phone's Back. A data-pop link inside it (another period, a "See also" figure) swaps the content
// in place. Without this script every link opens its page as before.
(function () {
  'use strict';
  let opener = null, pushed = false;

  function shade() { return document.querySelector('.cal-backdrop'); }

  function remove() {
    const s = shade();
    if (!s) return;
    s.remove();
    document.body.classList.remove('pop-open');
    document.removeEventListener('keydown', onKey);
    if (opener) opener.focus();
    opener = null;
  }

  function close() {  // undo our history step, so Back after closing doesn't reopen it
    if (pushed) { pushed = false; history.back(); } else remove();
  }

  function onKey(event) {
    if (event.key === 'Escape') { close(); return; }
    if (event.key !== 'Tab') return;
    const parts = shade().querySelectorAll('a[href], button, input, select, textarea, [tabindex="0"]');
    if (!parts.length) return;
    const first = parts[0], last = parts[parts.length - 1];
    if (event.shiftKey && document.activeElement === first) { last.focus(); event.preventDefault(); }
    else if (!event.shiftKey && document.activeElement === last) { first.focus(); event.preventDefault(); }
  }

  async function load(href) {
    const url = new URL(href, window.location.href);
    url.searchParams.set('part', '1');
    const reply = await fetch(url, { credentials: 'same-origin' });
    return reply.ok ? reply.text() : null;
  }

  async function open(link) {
    const html = await load(link.href);
    if (html === null) { window.location.href = link.href; return; }
    let s = shade();
    if (!s) {
      opener = link;
      s = document.createElement('div');
      s.className = 'cal-backdrop';
      s.addEventListener('click', (event) => {
        if (event.target === s || event.target === s.firstElementChild) close();
        else if (event.target.closest('.pop-close')) close();
      });
      document.body.appendChild(s);
      document.body.classList.add('pop-open');
      document.addEventListener('keydown', onKey);
      history.pushState({ pop: true }, '');
      pushed = true;
    }
    const holder = document.createElement('div');
    holder.innerHTML = html;
    s.replaceChildren(holder);
    s.querySelector('.cal-pop').setAttribute('aria-modal', 'true');
    if (window.figureChart) window.figureChart(s);
    s.querySelector('.pop-close').focus();
  }

  window.addEventListener('popstate', () => { if (shade()) { pushed = false; remove(); } });
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[data-pop]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    open(link);
  });
})();
