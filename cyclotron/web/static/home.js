// Home: Last night and Your figures hide and show, remembered on this device (v1 home.html, D0116).
{
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
                  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage off: not remembered */ } } };
  document.querySelectorAll('.section-toggle').forEach(t => {
    const body = document.getElementById(t.getAttribute('aria-controls')), key = 'home-' + body.id;
    const show = open => { body.hidden = !open; t.setAttribute('aria-expanded', String(open)); t.textContent = open ? 'Hide' : 'Show'; };
    if (store.get(key) === 'hidden') show(false);
    t.addEventListener('click', () => { const open = t.getAttribute('aria-expanded') !== 'true'; show(open); store.set(key, open ? 'shown' : 'hidden'); });
  });
}
