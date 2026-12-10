// Nerion landing page: the header's state, the menu on narrow screens, and blocks arriving as they scroll into view.
(function () {
  var header = document.querySelector('.site-header');
  var menu = document.querySelector('.menu');

  function onScroll() { header.classList.toggle('scrolled', window.scrollY > 24); }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  function setOpen(open) {
    header.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
  }
  menu.addEventListener('click', function () { setOpen(!header.classList.contains('open')); });
  header.querySelectorAll('nav a').forEach(function (a) { a.addEventListener('click', function () { setOpen(false); }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });

  var blocks = document.querySelectorAll('[data-reveal]');
  if (!('IntersectionObserver' in window)) {
    blocks.forEach(function (el) { el.classList.add('in'); });
    return;
  }
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) { entry.target.classList.add('in'); seen.unobserve(entry.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  blocks.forEach(function (el) { seen.observe(el); });
})();
