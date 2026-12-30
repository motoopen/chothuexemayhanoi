/* Compatibility for the shared header used by legacy standalone pages. */
(function () {
  function bindDrawerToggles() {
    document.querySelectorAll('[data-drawer-toggle]').forEach(function (button) {
      if (button.dataset.sharedToggleBound === 'true') return;
      button.dataset.sharedToggleBound = 'true';
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-drawer-toggle');
        var menu = id ? document.getElementById(id) : null;
        if (!menu) return;
        var open = menu.classList.toggle('open');
        button.classList.toggle('open', open);
        button.setAttribute('aria-expanded', String(open));
      });
    });
  }

  function bindStandaloneTaxonomyDropdown() {
    document.querySelectorAll('.taxonomy-dropdown').forEach(function (dropdown) {
      if (dropdown.dataset.sharedDropdownBound === 'true') return;
      dropdown.dataset.sharedDropdownBound = 'true';
      var toggle = dropdown.querySelector('.dropdown-toggle');
      if (!toggle) return;
      toggle.addEventListener('click', function (event) {
        event.preventDefault();
        var open = !dropdown.classList.contains('open');
        dropdown.classList.toggle('open', open);
        toggle.setAttribute('aria-expanded', String(open));
      });
    });
    document.addEventListener('click', function (event) {
      document.querySelectorAll('.taxonomy-dropdown[data-shared-dropdown-bound="true"]').forEach(function (dropdown) {
        if (!dropdown.contains(event.target)) {
          dropdown.classList.remove('open');
          var toggle = dropdown.querySelector('.dropdown-toggle');
          if (toggle) toggle.setAttribute('aria-expanded', 'false');
        }
      });
    });
  }

  /* Drawer accessibility, applied centrally whatever page script opens it (they all toggle
     .open on #drawer and .active on #drawerOverlay): closed drawer is inert (no hidden tab
     stops), Escape closes it, focus moves in on open and back to the hamburger on close,
     and the page behind does not scroll while it is open. */
  function enhanceDrawer() {
    var drawer = document.getElementById('drawer');
    var overlay = document.getElementById('drawerOverlay');
    var hamburger = document.getElementById('hamburger');
    if (!drawer || drawer.dataset.a11yEnhanced === 'true') return;
    drawer.dataset.a11yEnhanced = 'true';
    drawer.setAttribute('role', 'dialog');
    drawer.setAttribute('aria-modal', 'true');
    drawer.setAttribute('aria-label', 'Menu');
    if (hamburger) hamburger.setAttribute('aria-controls', 'drawer');
    var closeButton = document.getElementById('lb-close');
    closeButton?.addEventListener('click', function () { overlay?.click(); });
    drawer.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab' || !drawer.classList.contains('open')) return;
      const nodes = Array.from(drawer.querySelectorAll('button:not(:disabled), a[href]'))
        .filter(node => node.getClientRects().length && getComputedStyle(node).visibility === 'visible');
      const start = nodes[0], end = nodes[nodes.length - 1];
      if (e.shiftKey && e.target === start || !e.shiftKey && e.target === end) {
        e.preventDefault();
        (e.shiftKey ? end : start)?.focus();
      }
    });
    var wasOpen = null;
    function sync() {
      var open = drawer.classList.contains('open');
      if (open === wasOpen) return;
      drawer.inert = !open;
      document.documentElement.style.overflow = open ? 'hidden' : '';
      if (open) {
        var first = drawer.querySelector('a[href], button:not([disabled])');
        if (first) setTimeout(function () { try { first.focus({ preventScroll: true }); } catch (e) {} }, 60);
      } else if (wasOpen && hamburger && drawer.contains(document.activeElement)) {
        try { hamburger.focus({ preventScroll: true }); } catch (e) {}
      } else if (wasOpen && hamburger && document.activeElement === document.body) {
        try { hamburger.focus({ preventScroll: true }); } catch (e) {}
      }
      wasOpen = open;
    }
    sync();
    new MutationObserver(sync).observe(drawer, { attributes: true, attributeFilter: ['class'] });
    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape' || !drawer.classList.contains('open')) return;
      if (overlay) overlay.click();
      if (drawer.classList.contains('open')) {
        drawer.classList.remove('open');
        if (overlay) overlay.classList.remove('active');
        drawer.setAttribute('aria-hidden', 'true');
        if (hamburger) hamburger.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // Keep the original brand URL; use the matching local copy on network errors.
  const fallback = new URL('/chothuexemayhanoi/assets/images/brand/motoopen-logo-128.jpg', location.href);
  document.querySelectorAll('img[src*="postimg.cc/"][alt*="Motoopen"]').forEach(function (image) {
    function recover() { image.src = fallback.href; }
    if (image.complete && !image.naturalWidth) recover();
    else image.addEventListener('error', recover, {once:true});
  });

  // Close the focused dropdown without moving a keyboard user back to the top.
  document.querySelectorAll('.topbar .nav-dropdown').forEach(function (group) {
    var trigger = group.querySelector('.dropdown-toggle');
    if (!trigger) return;
    // Escape also dismisses a hover menu without taking focus from the article.
    function syncMenu() {
      var hovered = group.matches(':hover') && !group.hasAttribute('data-dismissed');
      trigger.setAttribute('aria-expanded', String(group.classList.contains('open') || hovered));
    }
    new MutationObserver(function () {
      group.toggleAttribute('data-dismissed', !group.classList.contains('open') && group.matches(':hover'));
      syncMenu();
    }).observe(group, { attributes:true, attributeFilter:['class'] });
    group.addEventListener('mouseenter', syncMenu);
    group.addEventListener('mouseleave', function () {
      group.removeAttribute('data-dismissed');
      syncMenu();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape' || (!group.matches(':hover') && !group.classList.contains('open'))) return;
      if (group.contains(document.activeElement)) trigger.focus({preventScroll:true});
      group.toggleAttribute('data-dismissed', group.matches(':hover'));
      group.classList.remove('open');
      syncMenu();
    });
    group.addEventListener('focusout', function (e) {
      if (e.relatedTarget && !group.contains(e.relatedTarget)) group.classList.remove('open');
    });
  });
  var current = location.pathname.replace(/index\.html$/, '');
  document.querySelectorAll('.topbar .nav-links a, .drawer a').forEach(function (link) {
    if (link.pathname === current && link.origin === location.origin)
      link.setAttribute('aria-current', 'page');
  });
  bindDrawerToggles();
  bindStandaloneTaxonomyDropdown();
  enhanceDrawer();
})();
