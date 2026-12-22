(() => {
  'use strict';

  // Draw paths between the real, clickable product marks. The layout determines the anchors.
  const svgNS = 'http://www.w3.org/2000/svg';
  function vector(tag, attrs) {
    const node = document.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  }
  function drawDiagram(diagram) {
    if (!diagram || !diagram.offsetWidth) return;
    const frame = diagram.getBoundingClientRect();
    const svg = diagram.querySelector('.paths');
    const vertical = getComputedStyle(diagram).getPropertyValue('--vertical').trim() === '1';
    const inline = getComputedStyle(diagram).getPropertyValue('--inline').trim() === '1';
    const nodes = Array.from(diagram.querySelectorAll('.lane'), (col) =>
      Array.from(col.querySelectorAll('.disc'), (disc) => {
        const box = disc.getBoundingClientRect();
        const x = box.x - frame.left + box.width / 2,
          y = box.y - frame.top + box.height / 2;
        const station = disc.closest('.station');
        const right = inline
          ? station.getBoundingClientRect().right - frame.left
          : vertical
            ? Math.max(
                ...Array.from(
                  station.querySelectorAll('.station-text span,.station-text strong'),
                  (part) => part.getBoundingClientRect().right,
                ),
              ) - frame.left
            : 0;
        return { x, y, r: box.width / 2, base: station.getBoundingClientRect().bottom - frame.top, right };
      }),
    );
    const geom = [frame.width, frame.height, vertical, inline, JSON.stringify(nodes)].join(':');
    if (diagram.dataset.drawn === geom) return;
    diagram.dataset.drawn = geom;
    svg.replaceChildren();
    svg.setAttribute('viewBox', '0 0 ' + frame.width + ' ' + frame.height);
    function place(label, x, y) {
      label.style.left = x + 'px';
      label.style.top = y + 'px';
    }
    function path(d, x, y, dir, order, feedback = false) {
      const group = vector('g', { class: feedback ? 'backline' : 'forward' });
      const line = vector('path', { d, 'stroke-width': 1.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
      const head = vector('path', {
        d: 'M-7,-4 L0,0 L-7,4',
        transform: 'translate(' + x + ' ' + y + ') rotate(' + dir + ')',
        'stroke-linecap': 'round',
        'stroke-linejoin': 'round',
        'stroke-width': 1.6,
      });
      const dot = vector('circle', { r: 3.25, class: 'flowing' });
      const run = vector('animateMotion', {
        path: d,
        dur: '5s',
        begin: order * 0.75 - 5 + 's',
        repeatCount: 'indefinite',
        keyTimes: '0;0.44;1',
        keyPoints: '0;1;1',
        calcMode: 'linear',
      });
      const fade = vector('animate', {
        attributeName: 'opacity',
        values: '0;1;1;0;0',
        keyTimes: '0;0.07;0.37;0.44;1',
        dur: '5s',
        begin: order * 0.75 - 5 + 's',
        repeatCount: 'indefinite',
      });
      dot.append(run, fade);
      group.append(line, head, dot);
      svg.append(group);
    }
    const labels = Array.from(diagram.querySelectorAll('.cargo:not(.reverse)'));
    for (let i = 1; i < nodes.length; i++) {
      const from = nodes[i - 1],
        to = nodes[i];
      const label = labels[i - 1];
      const split = from.length > 1 || to.length > 1;
      label.classList.toggle('fork-label', split);
      for (const a of from)
        for (const b of to) {
          if (vertical) {
            const y0 = split ? a.base + 4 : a.y + a.r + 4,
              y1 = b.y - b.r - 6,
              mid = (y0 + y1) * 0.5;
            const d = 'M' + a.x + ' ' + y0 + ' C' + a.x + ' ' + mid + ' ' + b.x + ' ' + mid + ' ' + b.x + ' ' + y1;
            path(d, b.x, y1, 90, i);
            place(label, b.x + 52, mid);
          } else {
            const x0 = inline ? a.right + 14 : a.x + a.r + 10,
              x1 = b.x - b.r - (inline ? 14 : 10);
            const mid = split && frame.width < 460 ? x0 + (x1 - x0) * (from.length > 1 ? 0.76 : 0.24) : (x0 + x1) / 2;
            const d = 'M' + x0 + ' ' + a.y + ' C' + mid + ' ' + a.y + ' ' + mid + ' ' + b.y + ' ' + x1 + ' ' + b.y;
            path(d, x1, b.y, 0, i);
            label.classList.toggle('tight', inline && x1 - x0 < label.offsetWidth + 6);
            place(label, mid, (a.y + b.y) / 2 - 15);
          }
        }
    }
    const back = diagram.querySelector('.reverse');
    if (!back) return;
    const revising = diagram.classList.contains('revision');
    const ret = diagram.classList.contains('return');
    const start = nodes[ret ? 3 : revising ? 2 : 1][0],
      finish = nodes[ret ? 1 : 0][0];
    if (vertical) {
      const x = frame.width - 10,
        src = start.right + 10,
        end = finish.right + 10;
      const y = start.y,
        Y = finish.y;
      const d =
        'M' +
        src +
        ' ' +
        y +
        'H' +
        (x - 8) +
        'Q' +
        x +
        ' ' +
        y +
        ' ' +
        x +
        ' ' +
        (y - 8) +
        'V' +
        (Y + 8) +
        'Q' +
        x +
        ' ' +
        Y +
        ' ' +
        (x - 8) +
        ' ' +
        Y +
        'H' +
        end;
      path(d, end, Y, 180, 3, true);
      place(back, x, (y + Y) * 0.5);
    } else if (revising) {
      const y0 = start.y - start.r - 6,
        y1 = finish.y - finish.r - 6,
        top = 12;
      const d =
        'M' +
        start.x +
        ' ' +
        y0 +
        'Q' +
        start.x +
        ' ' +
        top +
        ' ' +
        (start.x - 18) +
        ' ' +
        top +
        ' H' +
        (finish.x + 18) +
        ' Q' +
        finish.x +
        ' ' +
        top +
        ' ' +
        finish.x +
        ' ' +
        y1;
      path(d, finish.x, y1, 90, 3, true);
      place(back, (start.x + finish.x) * 0.5, top);
    } else {
      const y0 = start.base + 7,
        y1 = finish.base + 7,
        low = frame.height - 22;
      const d =
        'M' +
        start.x +
        ' ' +
        y0 +
        'V' +
        (low - 16) +
        ' Q' +
        start.x +
        ' ' +
        low +
        ' ' +
        (start.x - 16) +
        ' ' +
        low +
        'H' +
        (finish.x + 16) +
        ' Q' +
        finish.x +
        ' ' +
        low +
        ' ' +
        finish.x +
        ' ' +
        (low - 16) +
        ' V' +
        y1;
      path(d, finish.x, y1, -90, 3, true);
      place(back, (start.x + finish.x) * 0.5, low);
    }
  }
  function refreshDiagrams() {
    document.querySelectorAll('.diagram').forEach(drawDiagram);
  }
  const monitor = new ResizeObserver((entries) => entries.forEach((e) => drawDiagram(e.target.closest('.diagram'))));
  document.querySelectorAll('.diagram,.lane').forEach((el) => monitor.observe(el));
  window.addEventListener('resize', refreshDiagrams);
  document.fonts.ready.then(refreshDiagrams);
  for (const toggle of document.querySelectorAll('.read-dialog')) {
    toggle.addEventListener('click', () => {
      const more = document.getElementById(toggle.getAttribute('aria-controls'));
      const open = more.hidden;
      more.hidden = !open;
      const step = toggle.closest('.episode-row');
      const label = step.querySelector('h4').textContent;
      toggle.setAttribute('aria-label', (open ? '收起' : '展开') + label + '对话');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? '收起对话' : '查看对话';
      if (open && more.getBoundingClientRect().bottom > innerHeight - 12) step.scrollIntoView({ block: 'start' });
    });
  }
  const $ = (selector, base = document) => base.querySelector(selector);
  const menu = $('.menu'),
    nav = $('#nav'),
    primary = $('#primary');
  function toggleMenu(open) {
    nav.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.textContent = open ? '收起' : '菜单';
  }
  menu.addEventListener('click', () => toggleMenu(!nav.classList.contains('open')));
  document.addEventListener('click', (e) => {
    if (!menu.contains(e.target) && nav.classList.contains('open')) toggleMenu(false);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && nav.classList.contains('open')) {
      toggleMenu(false);
      menu.focus();
    }
  });
  const products = [...document.querySelectorAll('.app')];
  const jumps = products.map((item) => document.querySelector('.product-head nav a[href="#' + item.id + '"]'));
  let last = -1;
  function focusProduct() {
    if (primary.hidden) return;
    let here = 0;
    const threshold = Math.min(innerHeight * 0.38, 310);
    products.forEach((p, i) => {
      if (p.getBoundingClientRect().top <= threshold) here = i;
    });
    if (here === last) return;
    last = here;
    jumps.forEach((a, i) =>
      i === here ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current'),
    );
  }
  window.addEventListener('scroll', focusProduct, { passive: true });
  window.addEventListener('resize', focusProduct);
  const sheets = [...document.querySelectorAll('.sheet-start')];
  const steps = [...document.querySelectorAll('.episode-row')];
  const guide = $('.guide p'),
    help = guide.textContent,
    services = [...document.querySelectorAll('.service-link')];
  function trace(link) {
    const team = link?.dataset.group.split(',').map(Number);
    services.forEach((a, i) => a.classList.toggle('subdued', !!team && !team.includes(i)));
    guide.textContent = link?.dataset.note ?? help;
    guide.classList.toggle('specific', !!link);
  }
  for (const a of services) {
    a.addEventListener('pointerenter', (e) => {
      if (e.pointerType === 'mouse') trace(a);
    });
    a.addEventListener('pointerleave', () => trace(null));
    a.addEventListener('focus', () => trace(a));
    a.addEventListener('blur', () => trace(null));
    a.addEventListener('click', () => trace(null));
  }
  const industries = [...document.querySelectorAll('.industry-start')];
  const sheetPanels = Array.from(document.querySelectorAll('#story [role=tabpanel]'));
  let openSheet, openIndustry;
  const returns = document.querySelectorAll('.return-to-flow,.product-heading a');
  function rememberSection(source) {
    const sector = source.closest('#cases'),
      section = source.closest('#cases,#story');
    if (!section) return;
    const index = Array.from(section.querySelectorAll('[role=tab]')).findIndex(
      (t) => t.getAttribute('aria-selected') === 'true',
    );
    const destination = sector ? industries[index].id : source.closest('.episode-row').dataset.step;
    for (const back of returns) {
      back.href = '#' + destination;
      back.textContent = sector ? '返回行业场景 ↑' : '返回协作示例 ↑';
    }
  }
  document.querySelectorAll('.station').forEach((s) => s.addEventListener('click', () => rememberSection(s)));
  const legacy = new Map(
    Object.entries({
      main: 'primary',
      organization: 'org',
      products: 'tools',
      scenarios: 'cases',
      xuanji: 'xuangene',
      lingxi: 'knowisp',
      xiashuo: 'agentsbb',
    }),
  );
  const englishSections = new Map([...legacy].map(([oldName, newName]) => [newName, oldName]));
  function updateEnglishLink() {
    const current = location.hash.slice(1);
    const en = $('.switch-en');
    en.pathname = current === 'other' ? '/en/products/' : '/en/';
    if (current === 'other' || current === 'home') en.hash = '';
    else if (
      steps.some((step) => step.dataset.step === current) ||
      sheets.some((s) => s.id === current) ||
      industries.some((s) => s.id === current) ||
      current === 'story'
    )
      en.hash = 'scenarios';
    else en.hash = englishSections.get(current) || current;
  }
  document.addEventListener('DOMContentLoaded', () => {
    updateEnglishLink();
    window.addEventListener('hashchange', updateEnglishLink);
  });
  function route() {
    const fragment = location.hash.slice(1);
    const id = legacy.get(fragment) || fragment,
      directory = id === 'other';
    updateEnglishLink();
    primary.hidden = directory;
    $('#other').hidden = !directory;
    document.body.classList.toggle('subpage', directory);
    document.title = directory ? '其他商用产品 · quukk' : 'quukk · 让智能，成为生产力｜智能组织（AgentOrg）与多智能体协作平台';
    const row = steps.find((r) => r.dataset.step === id);
    let sheet = sheets.findIndex((s) => s.id === id);
    if (id === 'story') sheet = 0;
    if (row) sheet = sheetPanels.indexOf(row.closest('[role=tabpanel]'));
    const industry = industries.findIndex((anchor) => anchor.id === id);
    if (industry >= 0) {
      openIndustry(industry);
      $('#cases').scrollIntoView({ block: 'start' });
    } else if (sheet >= 0) {
      openSheet(sheet);
      const target = row?.querySelector('.step-top');
      const story = $('#story');
      story.scrollIntoView({ block: 'start' });
      // The first handoff doubles as a legacy entry point for each sheet.
      if (
        target &&
        row.previousElementSibling?.classList.contains('episode-row') &&
        target.getBoundingClientRect().bottom > innerHeight - 10
      ) {
        target.scrollIntoView({ block: 'center' });
      }
    } else if (directory || id === 'home' || !id) window.scrollTo(0, 0);
    else {
      const target = document.getElementById(id);
      (target?.closest('#platforms') || target)?.scrollIntoView({ block: 'start' });
    }
    refreshDiagrams();
    focusProduct();
  }

  for (const item of products) {
    const toggle = $('.zoom', item),
      screen = $('.screen', item);
    toggle.onclick = () => {
      const enlarged = item.classList.toggle('enlarged');
      toggle.setAttribute('aria-expanded', String(enlarged));
      toggle.setAttribute('aria-label', (enlarged ? '还原' : '放大') + toggle.dataset.name + '界面');
      $('span', toggle).textContent = enlarged ? '还原大小' : '放大查看';
      if (enlarged) {
        screen.tabIndex = 0;
        screen.scrollLeft = 0;
        screen.parentElement.scrollIntoView({ block: 'start' });
      } else {
        screen.removeAttribute('tabindex');
        screen.scrollLeft = 0;
        item.scrollIntoView({ block: 'start' });
      }
      focusProduct();
    };
  }
  for (const section of document.querySelectorAll('[data-switch]')) {
    const tabs = [...section.querySelectorAll('[role=tab]')];
    const next = $('#next', section);
    let selected = 0;
    function select(i) {
      selected = (i + tabs.length) % tabs.length;
      tabs.forEach((tab, j) => {
        const active = selected === j;
        tab.tabIndex = active ? 0 : -1;
        tab.setAttribute('aria-selected', String(active));
        document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
      });
      document
        .getElementById(tabs[selected].getAttribute('aria-controls'))
        .querySelectorAll('.diagram')
        .forEach(drawDiagram);
      if (next) next.textContent = selected === 0 ? '看解决方案　→' : '回看问题　↑';
    }
    function activate(i) {
      select(i);
      const hash = '#' + (next ? sheets : industries)[selected].id;
      if (location.hash !== hash) history.replaceState(null, '', hash);
      updateEnglishLink();
      if (next) {
        const top = section.getBoundingClientRect().top;
        if (top < 0 || top > innerHeight * 0.2) section.scrollIntoView({ block: 'start' });
      } else if (tabs[0].getBoundingClientRect().top < 0) tabs[0].parentElement.scrollIntoView({ block: 'start' });
    }
    tabs.forEach((tab, i) => {
      tab.onclick = () => activate(i);
      tab.onkeydown = (e) => {
        const keys = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 };
        if (e.key in keys) {
          e.preventDefault();
          activate(keys[e.key]);
          tabs[selected].focus();
        }
      };
    });
    if (next) {
      openSheet = select;
      next.onclick = () => {
        activate(selected + 1);
        section.scrollIntoView({ block: 'start' });
        tabs[selected].focus({ preventScroll: true });
      };
    } else openIndustry = select;
    select(0);
  }
  window.addEventListener('hashchange', route);
  route();
})();
