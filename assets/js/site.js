// Shared Motoopen navigation behavior for Jekyll/blog pages.
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('in'); });

    // Give keyboard users a scroll stop only when a table actually overflows.
    const tables = document.querySelectorAll('.blog-content table:not([tabindex])');
    if (tables.length) {
      function syncTables() {
        tables.forEach(table => {
          if (table.scrollWidth > table.clientWidth + 1) table.tabIndex = 0;
          else table.removeAttribute('tabindex');
        });
      }
      syncTables();
      if ('ResizeObserver' in window) {
        const sizeObserver = new ResizeObserver(syncTables);
        tables.forEach(table => sizeObserver.observe(table));
      } else window.addEventListener('resize', syncTables, {passive:true});
    }

    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('in');
            io.unobserve(entry.target);
          }
        });
      }, { rootMargin: '0px 0px -10% 0px', threshold: 0.06 });
      document.querySelectorAll('.reveal:not(.in)').forEach(function (el) { io.observe(el); });
    }

    const topbar = document.getElementById('topbar');
    const hamburger = document.getElementById('hamburger');
    const drawer = document.getElementById('drawer');
    const overlay = document.getElementById('drawerOverlay');

    function setTopOffset() {
      const height = topbar && topbar.getBoundingClientRect ? topbar.getBoundingClientRect().height : 76;
      document.documentElement.style.setProperty('--top-offset', (height + 8) + 'px');
    }

    function openDrawer(open) {
      if (!drawer || !overlay) return;
      drawer.classList.toggle('open', !!open);
      overlay.classList.toggle('active', !!open);
      drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
      if (hamburger) hamburger.setAttribute('aria-expanded', String(!!open));
    }

    hamburger?.addEventListener('click', function () { openDrawer(!drawer?.classList.contains('open')); });
    overlay?.addEventListener('click', function () { openDrawer(false); });
    drawer?.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () { openDrawer(false); });
    });

    drawer?.querySelectorAll('[data-drawer-toggle]').forEach(function (button) {
      if (button.dataset.sharedToggleBound === 'true') return;
      button.addEventListener('click', function () {
        const menu = document.getElementById(button.getAttribute('data-drawer-toggle'));
        const open = menu?.classList.toggle('open');
        button.classList.toggle('open', !!open);
        button.setAttribute('aria-expanded', String(!!open));
      });
    });

    const dropdowns = Array.from(document.querySelectorAll('.nav-dropdown'));
    dropdowns.forEach(function (dropdown) {
      if (dropdown.dataset.sharedDropdownBound === 'true') return;
      const toggle = dropdown.querySelector('.dropdown-toggle');
      toggle?.addEventListener('click', function (event) {
        event.preventDefault();
        const nextOpen = !dropdown.classList.contains('open');
        dropdowns.forEach(function (item) {
          item.classList.remove('open');
          item.querySelector('.dropdown-toggle')?.setAttribute('aria-expanded', 'false');
        });
        dropdown.classList.toggle('open', nextOpen);
        toggle.setAttribute('aria-expanded', String(nextOpen));
      });
    });
    document.addEventListener('click', function (event) {
      dropdowns.forEach(function (dropdown) {
        if (!dropdown.contains(event.target)) {
          dropdown.classList.remove('open');
          dropdown.querySelector('.dropdown-toggle')?.setAttribute('aria-expanded', 'false');
        }
      });
    });

    if (topbar && 'ResizeObserver' in window) {
      new ResizeObserver(setTopOffset).observe(topbar, { box: 'border-box' });
    } else {
      setTopOffset();
      window.addEventListener('resize', setTopOffset, { passive: true });
    }
    window.addEventListener('resize', function () {
      // Switching to the desktop layout removes the trigger, so release the modal too.
      if (drawer?.classList.contains('open') && hamburger && !hamburger.getClientRects().length) {
        const restore = drawer.contains(document.activeElement);
        openDrawer(false);
        if (restore) topbar?.querySelector('.nav-links a')?.focus({preventScroll:true});
      }
    }, { passive: true });
    window.addEventListener('scroll', function () {
      topbar?.classList.toggle('scrolled', window.scrollY > 8);
    }, { passive: true });

    const DARK_KEY = 'darkModeEnabled';
    const darkButtons = [
      document.getElementById('toggle-dark-desktop'),
      document.getElementById('toggle-dark-mobile'),
      document.getElementById('drawerToggleDark')
    ];

    function applyDark(on) {
      document.body.classList.toggle('dark', !!on);
      try { localStorage.setItem(DARK_KEY, on ? 'true' : 'false'); } catch (e) {}
      darkButtons.forEach(button => button?.setAttribute('aria-pressed', String(!!on)));
      const icon = on ? '<i class="fa-solid fa-sun"></i>' : '<i class="fa-solid fa-moon"></i>';
      darkButtons.slice(0, 2).forEach(function (button) { if (button) button.innerHTML = icon; });
      const drawerButton = darkButtons[2];
      if (drawerButton) {
        const firstIcon = drawerButton.querySelector('i');
        if (firstIcon) firstIcon.className = on ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
        drawerButton.classList.toggle('active', !!on);
      }
    }

    let pref = null;
    try { pref = localStorage.getItem(DARK_KEY); } catch (e) {}
    if (pref === null) pref = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'true' : 'false';
    applyDark(pref === 'true');

    darkButtons.forEach(function (button) {
      button?.addEventListener('click', function () { applyDark(!document.body.classList.contains('dark')); });
    });
    window.addEventListener('touchstart', function () {}, { passive: true });

    // Article TOC: closed by default (mobile-first), opened on wide screens.
    const toc = document.getElementById('article-toc');
    if (toc && window.matchMedia && window.matchMedia('(min-width: 1024px)').matches) toc.open = true;
  });
})();
