// Share the rate and the call intent. The starting monthly quote is in the HTML.
(() => {
  const picker = document.querySelector('.lb-picker');
  if (!picker) return;
  const rates = {
    day: ['150–200k/ngày', 'theo ngày'],
    week: ['600–1.000k/tuần', 'theo tuần'],
    month: ['1–2 triệu/tháng', 'theo tháng']
  };
  const amount = document.getElementById('hminiPrice');
  const label = document.getElementById('hminiCtaLabel');
  const options = [...picker.querySelectorAll('button')];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  options.forEach((option, i) => {
    option.addEventListener('click', () => {
      if (option.getAttribute('aria-pressed') === 'true') return;
      options.forEach(button => button.setAttribute('aria-pressed', String(button === option)));
      [amount.textContent, label.textContent] = rates[option.dataset.plan];
      if (!reduce.matches) amount.animate?.(
        [{opacity:.65, transform:'translateY(4px)'}, {opacity:1, transform:'none'}],
        {duration:240, easing:'cubic-bezier(.2,.7,.2,1)'}
      );
    });
    option.addEventListener('keydown', e => {
      if (!['ArrowLeft','ArrowRight'].includes(e.key)) return;
      e.preventDefault();
      const next = options[(i + (e.key === 'ArrowLeft' ? -1 : 1) + options.length) % options.length];
      next.focus();
      next.click();
    });
  });

  // Stack rental rates using the real column headers on both price tables.
  const ledger = document.querySelector('#lb-ledger table');
  if (ledger?.tHead?.rows[0]) {
    const labels = [...ledger.tHead.rows[0].cells].map(cell => cell.textContent);
    ledger.setAttribute('role', 'table');
    ledger.querySelectorAll('thead, tbody').forEach(group => group.setAttribute('role','rowgroup'));
    for (const row of ledger.rows) {
      row.setAttribute('role','row');
      let column = 0;
      for (const cell of row.cells) {
        if (cell.tagName === 'TD') {
          cell.setAttribute('role','cell');
          if (cell.colSpan === 1) cell.dataset.label = labels[column];
        } else cell.setAttribute('role',cell.scope === 'row' ? 'rowheader' : 'columnheader');
        column += cell.colSpan;
      }
    }
    ledger.classList.add('lb-stacked');
  }
  // Only the homepage offers a second, condensed view.
  const compare = document.querySelector('.lb-compare');
  if (compare) {
    const buttons = [...compare.querySelectorAll('button')];
    function showPrices(selected) {
      buttons.forEach(button => {
        button.setAttribute('aria-pressed', String(button === selected));
        document.getElementById(button.getAttribute('aria-controls')).hidden = button !== selected;
      });
    }
    buttons.forEach(button => button.addEventListener('click', () => showPrices(button)));
    showPrices(buttons[matchMedia('(max-width:700px)').matches ? 0 : 1]);
    compare.hidden = false;
  }

  const rail = document.getElementById('lb-fleet');
  const controls = document.querySelector('.lb-switch');
  if (!rail || !controls) return;
  const [back, forward] = controls.querySelectorAll('button');
  const cards = [...rail.children];
  function update() {
    const end = rail.scrollWidth - rail.clientWidth;
    controls.hidden = end < 2;
    back.setAttribute('aria-disabled', String(rail.scrollLeft < 2));
    forward.setAttribute('aria-disabled', String(rail.scrollLeft >= end - 2));
  }
  function move(dir) {
    const delta = cards[1].offsetLeft - cards[0].offsetLeft;
    rail.scrollBy({left: delta * dir, behavior: reduce.matches ? 'instant' : 'smooth'});
  }
  back.addEventListener('click', () => move(-1));
  forward.addEventListener('click', () => move(1));
  rail.addEventListener('keydown', e => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    move(e.key === 'ArrowRight' ? 1 : -1);
  });
  rail.addEventListener('scroll', update, {passive:true});
  // The first observer notification already measures the rail after layout.
  if ('ResizeObserver' in window) {
    new ResizeObserver(update).observe(rail);
  } else {
    window.addEventListener('resize', update);
    update();
  }
})();
