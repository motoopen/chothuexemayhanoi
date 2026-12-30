// Service page controls. Global navigation and appearance live in site.js.
(() => {
  const tocFab = document.getElementById('tocFab');
  const tocDrawer = document.getElementById('tocDrawer');
  const tocList = document.getElementById('tocList');

  const home = document.body.classList.contains('long-bien');
  const selectors = {
    contact: 'main h1, main h2, .mapp-card .mapp-h1, .mapp-card .mapp-h2, .mapp-card .sx-head, .mapp-card .sx-rev h2',
    tips: 'main .mapp-h2',
    body: '.mapp-card .mapp-h2',
    all: 'main h2, .mapp-card .sx-head, .mapp-card .sx-rev h2'
  };
  function buildTOC() {
    const h2s = Array.from(document.querySelectorAll(selectors[tocFab.dataset.toc] || selectors.all));
    // Match the pre-redesign anchor numbers even when sections move.
    const originalOrder = home ? [4, 5, 6, 7, 1, 2, 3] : [];
    tocList.replaceChildren(...h2s.map((heading, i) => {
      if (!heading.id) heading.id = 'h2-toc-' + (originalOrder[i] || i + 1);
      const link = document.createElement('a');
      link.href = '#' + heading.id;
      link.textContent = heading.textContent.trim();
      return link;
    }));
    tocList.querySelectorAll?.('a')?.forEach?.(a => {
      a.addEventListener('click', () => { tocDrawer.classList.remove('open'); tocFab.setAttribute('aria-expanded', 'false'); });
    });
  }
  buildTOC();
  function showChapter() {
    let target = document.getElementById(location.hash.slice(1));
    const chapter = target?.closest('.lb-chapter');
    if (!chapter || chapter.open) return;
    chapter.open = true;
    requestAnimationFrame(() => target.scrollIntoView({block: 'start'}));
  }
  showChapter();
  window.addEventListener('hashchange', showChapter);
  tocList.addEventListener('click', e => {
    const id = e.target.closest('a')?.hash.slice(1);
    const chapter = id && document.getElementById(id)?.closest('.lb-chapter');
    if (chapter) chapter.open = true;
  });
  tocFab.addEventListener('click', (e) => {
    e.stopPropagation();
    const isOpen = tocDrawer.classList.toggle('open');
    tocFab.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) tocList.querySelector('a')?.focus({preventScroll:true});
  });
  document.addEventListener('click', (e) => {
    if (!tocDrawer.contains(e.target) && e.target !== tocFab) {
      tocDrawer.classList.remove('open');
      tocFab.setAttribute('aria-expanded', 'false');
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (tocDrawer.classList.contains('open')) tocFab.focus();
      tocDrawer.classList.remove('open');
      tocFab.setAttribute('aria-expanded', 'false');
    }
  });

  /* ===== FAQ polish ===== */
  const faqs = document.querySelectorAll(home ? '.faq, .seoo-faq' : '.faq, .mapp-card'); 
  faqs.forEach(faqContainer => {
    if (faqContainer) {
      faqContainer.addEventListener('toggle', (e) => {
        if (e.target.tagName === 'DETAILS' && e.target.open && !e.target.closest('.lb-chapter')) {
          faqContainer.querySelectorAll('details').forEach(d => {
            if (d !== e.target) d.removeAttribute('open');
          });
        }
      }, true);
    }
  });

  const miniToggle = document.getElementById('miniAppToggle');
  const miniSheet = document.getElementById('miniAppSheet');
  if (miniToggle && miniSheet) {
    miniToggle.addEventListener('click', (e) => {
      e.stopPropagation();
      const show = miniSheet.style.display !== 'block';
      miniSheet.style.display = show ? 'block' : 'none';
      miniToggle.setAttribute('aria-expanded', String(show));
    });
    document.addEventListener('click', (e) => {
      if (!miniSheet.contains(e.target) && e.target !== miniToggle) {
        miniSheet.style.display = 'none';
        miniToggle.setAttribute('aria-expanded', 'false');
      }
    });
    miniSheet.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
      miniSheet.style.display = 'none';
      miniToggle.setAttribute('aria-expanded', 'false');
    }));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        miniSheet.style.display = 'none';
        miniToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }


  const pricePage = document.getElementById('mapp-banggia');
  const more = document.querySelector('.lb-more');
  if (pricePage && more?.pathname === location.pathname) {
    more.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      location.hash = pricePage.id;
    });
  }
})();
