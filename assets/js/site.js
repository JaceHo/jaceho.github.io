/* site.js — the only JavaScript this site needs.
 *
 * Everything here is progressive: with JS off, blocked, or reduced-motion on,
 * the page is complete and readable. Nothing is hidden by CSS until `motion`
 * lands on <html>, so a failed script can never leave a blank page.
 *
 * The one job: fade each section up the first time it comes into view.
 * Every other bit of motion on this site is pure CSS on :hover / :focus.
 */
(function () {
  var root = document.documentElement;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;

  var sections = [].slice.call(document.querySelectorAll('#main > section'));
  if (!sections.length) return;

  root.classList.add('motion');

  var reveal = function (el) { el.classList.add('in'); };

  if (!('IntersectionObserver' in window)) {
    sections.forEach(reveal);
    return;
  }

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      reveal(entry.target);
      io.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -10% 0px', threshold: 0.08 });

  sections.forEach(function (el, i) {
    el.style.transitionDelay = Math.min(i, 5) * 65 + 'ms';
    io.observe(el);
  });

  /* Safety net: if the observer never fires (hidden tab, exotic engine), the
     copy must not stay invisible. */
  setTimeout(function () { sections.forEach(reveal); }, 1600);
})();
