/* Theme switch + layout audit for static HTML decks.
   ?theme=executive-editorial   switch theme
   ?audit=1                     outline overflow/overlap/small-text issues and
                                write JSON to the deck-audit script element. */

(() => {
  const THEMES = [
    'executive-editorial',
    'venture-narrative',
    'product-minimalism',
    'technical-precision',
    'research-intelligence',
    'brand-keynote',
  ];

  const params = new URLSearchParams(window.location.search);
  const requestedTheme = params.get('theme');
  if (THEMES.includes(requestedTheme)) {
    document.documentElement.dataset.theme = requestedTheme;
  }

  /* Fit the fixed 1600×900 canvas to a normal browser window on screen.
     Printing keeps the original size so PDF export is unaffected. */
  const fitDeck = () => {
    if (!document.body.classList.contains('deck')) return;
    const availableW = Math.max(320, window.innerWidth - 56);
    const availableH = Math.max(240, window.innerHeight - 56);
    const scale = Math.min(1, availableW / 1600, availableH / 900);
    document.querySelectorAll('.slide').forEach((slide) => {
      slide.style.zoom = String(scale);
    });
    document.body.dataset.deckScale = scale.toFixed(3);
  };

  fitDeck();
  window.addEventListener('resize', fitDeck);

  const auditEnabled = params.get('audit') === '1';
  if (!auditEnabled) return;

  const textOf = (el) => (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 80);
  const rectOf = (r) => ({
    x: Math.round(r.left),
    y: Math.round(r.top),
    w: Math.round(r.width),
    h: Math.round(r.height),
  });

  const SELECTOR = [
    'h1', 'h2', 'h3', 'p', 'li', 'td', 'th', 'figcaption',
    '.kpi-value', '.title', '.assertion', '.lede', '.panel', '.layer',
    '.flow-step', '.callout', '.insight', '.matrix-cell', '.data-table',
    '.takeaway', '.quote-text', '.scene-title', '.product-copy', '.arch-side',
    '.chart-block', '.timeline',
  ].join(',');

  const audit = () => {
    const issues = [];

    document.querySelectorAll('.slide').forEach((slide, slideIndex) => {
      const slideRect = slide.getBoundingClientRect();
      const source = slide.querySelector('.source');
      const footer = slide.querySelector('.footer');
      const contentLimit = source
        ? source.getBoundingClientRect().top - 4
        : slideRect.bottom - 16;

      slide.querySelectorAll(SELECTOR).forEach((el) => {
        if (el.closest('.source, .footer, .screen-only')) return;
        const rect = el.getBoundingClientRect();
        if (!rect.width || !rect.height) return;

        const outside =
          rect.left < slideRect.left - 1 ||
          rect.right > slideRect.right + 1 ||
          rect.top < slideRect.top - 1 ||
          rect.bottom > slideRect.bottom + 1;

        if (outside) {
          el.classList.add('audit-outline');
          issues.push({
            slide: slideIndex + 1,
            type: 'outside-slide',
            text: textOf(el),
            rect: rectOf(rect),
          });
        }

        if (rect.bottom > contentLimit) {
          el.classList.add('audit-outline');
          issues.push({
            slide: slideIndex + 1,
            type: 'overlap-footer',
            text: textOf(el),
            rect: rectOf(rect),
            contentLimit: Math.round(contentLimit),
          });
        }
      });

      const leaves = slide.querySelectorAll('p, li, td, th, span, h1, h2, h3, text');
      leaves.forEach((el) => {
        if (el.children.length) return;
        if (!(el.textContent || '').trim()) return;
        if (el.closest('.source, .footer, .screen-only, .audit-badge')) return;
        const size = parseFloat(window.getComputedStyle(el).fontSize);
        if (Number.isFinite(size) && size < 12) {
          el.classList.add('audit-outline');
          issues.push({
            slide: slideIndex + 1,
            type: 'small-text',
            text: textOf(el),
            size,
          });
        }
      });
    });

    const badge = document.createElement('div');
    badge.className = 'audit-badge' + (issues.length ? '' : ' is-ok');
    badge.textContent = issues.length
      ? `AUDIT ${issues.length} issue(s) · ` + issues.slice(0, 3).map((i) => `s${i.slide}:${i.type}`).join(' · ')
      : 'AUDIT OK · 1600×900 · no overflow / overlap / small text';
    document.body.appendChild(badge);

    document.documentElement.dataset.audit = String(issues.length);

    const payload = {
      file: window.location.pathname.split('/').pop(),
      theme: document.documentElement.dataset.theme,
      size: { width: 1600, height: 900 },
      issues,
    };
    const script = document.createElement('script');
    script.type = 'application/json';
    script.id = 'deck-audit';
    script.textContent = JSON.stringify(payload);
    document.body.appendChild(script);
  };

  const start = () => window.setTimeout(audit, 350);
  if (document.readyState === 'complete') start();
  else window.addEventListener('load', start);

})();
