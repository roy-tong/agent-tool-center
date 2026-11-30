/* Reference motion runtime for static HTML decks.
   Not an animation engine: covers only the recipes in references/deck-motion.md.
   Production decks should use Slidev/Presenton equivalents where possible. */

(() => {
  const html = document.documentElement;
  const slides = Array.from(document.querySelectorAll('.slide'));
  if (!slides.length) return;

  const params = new URLSearchParams(window.location.search);
  const staticMode = params.get('static') === '1';
  const motionMode = params.get('motion') === '1';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const indexChildren = (root, selector, max) => {
    root.querySelectorAll(selector).forEach((el, i) => {
      el.style.setProperty('--i', String(Math.min(i, max)));
    });
  };

  slides.forEach((slide) => {
    indexChildren(slide, '[data-motion="stagger"] > *', 5);
    indexChildren(slide, '[data-motion="flow_reveal"] .flow-step', 5);
    indexChildren(slide, '[data-motion="chart_grow"] .bar-a, [data-motion="chart_grow"] .bar-b', 6);
  });

  if (motionMode && !reduced && !staticMode) html.classList.add('motion-ready');

  const reveal = (el) => el.classList.add('is-in');

  const revealSlide = (slide) => {
    slide.querySelectorAll('[data-motion]').forEach(reveal);
  };

  const revealAll = () => slides.forEach(revealSlide);

  const replay = (el) => {
    const targets = el ? [el] : Array.from(document.querySelectorAll('[data-motion]'));
    targets.forEach((target) => {
      target.classList.remove('is-in');
      void target.offsetWidth;
      requestAnimationFrame(() => target.classList.add('is-in'));
    });
  };

  /* Motion is opt-in via ?motion=1: default pages show the final state, so a
     throttled iframe, failed script, or print never hides content. For
     step-by-step presenting, use v-click in Slidev or add .is-in yourself.
     ?static=1 also forces the final state. */
  if (motionMode && !staticMode) {
    requestAnimationFrame(() => {
      window.setTimeout(revealAll, reduced ? 0 : 80);
    });
  }

  window.addEventListener('beforeprint', revealAll);

  document.addEventListener('keydown', (event) => {
    if (event.key === 'r' || event.key === 'R') replay();
  });

  window.DeckMotion = { revealAll, revealSlide, replay };
})();
