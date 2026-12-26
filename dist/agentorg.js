(() => {
  'use strict';

  const isEn = document.documentElement.lang.startsWith('en');
  const defaultTitle = document.title;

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
      toggle.setAttribute(
        'aria-label',
        isEn ? (open ? 'Hide ' : 'Read ') + label + ' dialogue' : (open ? '收起' : '展开') + label + '对话',
      );
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = isEn ? (open ? 'Hide dialogue' : 'Read dialogue') : open ? '收起对话' : '查看对话';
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
    menu.textContent = isEn ? (open ? 'Close' : 'Menu') : open ? '收起' : '菜单';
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
      back.textContent = isEn
        ? sector
          ? 'Back to industry cases ↑'
          : 'Back to walkthrough ↑'
        : sector
          ? '返回行业场景 ↑'
          : '返回协作示例 ↑';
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
  function updateLanguageLink() {
    const switcher = $('.switch-en');
    if (!switcher) return;
    const current = location.hash.slice(1);
    const canonical = legacy.get(current) || current;
    switcher.pathname = isEn ? '/' : '/en/';
    switcher.hash = !canonical || canonical === 'home' ? '' : '#' + canonical;
  }
  document.addEventListener('DOMContentLoaded', () => {
    updateLanguageLink();
    window.addEventListener('hashchange', updateLanguageLink);
  });
  function route() {
    const fragment = location.hash.slice(1);
    const id = legacy.get(fragment) || fragment,
      directory = id === 'other';
    updateLanguageLink();
    primary.hidden = directory;
    $('#other').hidden = !directory;
    document.body.classList.toggle('subpage', directory);
    document.title = directory
      ? isEn
        ? 'More commercial products · quukk'
        : '其他商用产品 · quukk'
      : defaultTitle;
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
      toggle.setAttribute(
        'aria-label',
        isEn
          ? (enlarged ? 'Restore ' : 'Enlarge ') + toggle.dataset.name + ' screenshot'
          : (enlarged ? '还原' : '放大') + toggle.dataset.name + '界面',
      );
      $('span', toggle).textContent = isEn
        ? enlarged
          ? 'Actual width'
          : 'Enlarge view'
        : enlarged
          ? '还原大小'
          : '放大查看';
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
      if (next)
        next.textContent = isEn
          ? selected === 0
            ? 'See how they solved it →'
            : 'Back to the problem ↑'
          : selected === 0
            ? '看解决方案　→'
            : '回看问题　↑';
    }
    function activate(i) {
      select(i);
      const hash = '#' + (next ? sheets : industries)[selected].id;
      if (location.hash !== hash) history.replaceState(null, '', hash);
      updateLanguageLink();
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

  // Living dawn riverscape: wind-swaying bamboo leaves, coupled dappled stone shadows, and perspective water ripples.
  function initHeroMotion() {
    const hero = document.querySelector('.hero');
    const sourceImg = hero?.querySelector('img.landscape');
    if (!hero || !sourceImg) return;

    const reduceQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const canvas = document.createElement('canvas');
    canvas.className = 'landscape-motion';
    canvas.setAttribute('aria-hidden', 'true');
    sourceImg.after(canvas);

    const gl =
      canvas.getContext('webgl', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' }) ||
      canvas.getContext('experimental-webgl', { alpha: false, antialias: false, depth: false, stencil: false });
    if (!gl) {
      canvas.remove();
      return;
    }

    const vertSrc = `
      attribute vec2 aPos;
      varying vec2 vUv;
      void main() {
        vUv = vec2(aPos.x * 0.5 + 0.5, 0.5 - aPos.y * 0.5);
        gl_Position = vec4(aPos, 0.0, 1.0);
      }
    `;

    const fragSrc = `
      precision highp float;
      varying vec2 vUv;
      uniform sampler2D uImage;
      uniform sampler2D uMask;
      uniform vec2 uUvOffset;
      uniform vec2 uUvScale;
      uniform float uTime;

      void main() {
        vec2 uv = clamp(uUvOffset + vUv * uUvScale, vec2(0.001), vec2(0.999));
        vec4 ctrl = texture2D(uMask, uv);
        float foliage = ctrl.r;
        float shadowRecv = ctrl.g;
        float water = ctrl.b;
        float dappleHere = ctrl.a - 0.6117647;

        float t = uTime;
        float intro = smoothstep(0.0, 1.35, t);
        float gust = (0.66 + 0.34 * (0.62 * sin(t * 0.46) + 0.38 * cos(t * 0.29 + 0.85))) * intro;

        // 1. Bamboo leaves & shore ferns swaying and fluttering in the dawn breeze
        vec2 leafDisp = vec2(0.0);
        float swayPrimary = 0.0;
        if (foliage > 0.002) {
          float branchPhase = uv.x * 8.2 - uv.y * 3.4;
          swayPrimary = sin(t * 1.28 + branchPhase) * 0.64 + sin(t * 2.10 + branchPhase * 1.24 + 1.15) * 0.36;
          float swayLift = cos(t * 1.28 + branchPhase) * 0.32 + sin(t * 2.44 + uv.x * 11.2) * 0.22;
          float bladePhase = uv.x * 32.0 + uv.y * 24.0;
          float flutterX = sin(t * 3.72 + bladePhase) * 0.30 + sin(t * 4.95 + uv.x * 48.0 - uv.y * 37.0) * 0.15;
          float flutterY = cos(t * 3.98 + bladePhase * 1.12) * 0.25;
          leafDisp = vec2(
            swayPrimary * 0.0104 + flutterX * 0.0034,
            swayLift * 0.0056 + flutterY * 0.0026
          ) * gust * foliage;
        }

        // 2. 3D perspective river ripples & undulating golden Q reflection
        vec2 waterDisp = vec2(0.0);
        float crest = 0.0;
        float shore = 0.0;
        float fg = 0.0;
        if (water > 0.002) {
          shore = water * water * (3.0 - 2.0 * water);
          float persp = 1.0 / max(0.050, uv.y - 0.624);
          fg = smoothstep(0.70, 0.99, uv.y);

          float w1 = sin(persp * 5.9 + uv.x * 16.5 - t * 2.02);
          float w2 = sin(persp * 9.9 - uv.x * 24.5 - t * 2.62 + 1.35);
          float w3 = sin(persp * 16.4 + uv.x * 39.0 - t * 3.52 + 2.65);
          float w4 = sin((uv.y - 0.74) * 54.0 + sin(uv.x * 13.5 + t * 0.88) * 2.1 - t * 1.72);

          float waveMixU = w1 * 0.42 + w2 * 0.30 + w3 * 0.14 + w4 * 0.30;
          float waveMixV = w1 * 0.50 + w2 * 0.34 + w3 * 0.18;
          crest = w1 * 0.42 + w2 * 0.36 + w3 * 0.26;

          waterDisp = vec2(
            waveMixU * 0.0092 * (0.36 + 0.64 * fg),
            waveMixV * 0.0034 * (0.30 + 0.70 * fg)
          ) * (0.82 + 0.18 * gust) * intro * shore;

          float probeWater = texture2D(uMask, clamp(uv + waterDisp, vec2(0.001), vec2(0.999))).b;
          waterDisp *= smoothstep(0.14, 0.60, probeWater);
        }

        vec2 sampleUv = clamp(uv - leafDisp + waterDisp, vec2(0.001), vec2(0.999));
        vec3 col = texture2D(uImage, sampleUv).rgb;

        if (foliage > 0.05) {
          col *= 1.0 + vec3(0.056, 0.048, 0.015) * swayPrimary * foliage * gust;
        }

        // 3. Coupled dappled bamboo-leaf shadows gliding across the rigid Q stone & sunlit rocks
        if (shadowRecv > 0.003 && intro > 0.001) {
          vec2 drift1 = vec2(
            sin(t * 1.28 + uv.y * 3.5) * 0.66 + sin(t * 2.10 - uv.x * 4.2 + 1.15) * 0.34,
            cos(t * 1.28 + uv.x * 3.8) * 0.56 + sin(t * 2.26 + uv.y * 4.9) * 0.44
          ) * 0.0205 * gust;
          vec2 drift2 = vec2(
            cos(t * 0.94 - uv.y * 4.4 + 0.7),
            sin(t * 1.52 + uv.x * 4.7)
          ) * 0.0130 * gust;

          float d1 = texture2D(uMask, clamp(uv - drift1, vec2(0.001), vec2(0.999))).a - 0.6117647;
          float d2 = texture2D(uMask, clamp(uv + drift2, vec2(0.001), vec2(0.999))).a - 0.6117647;
          float bakedDelta = ((d1 * 0.70 + d2 * 0.46) - dappleHere * 0.88) * intro;

          vec2 p = vec2(uv.x * 1.7768, uv.y);
          vec2 windShift = vec2(
            (sin(t * 1.28) * 0.64 + sin(t * 2.10 + 1.15) * 0.36) * 0.038,
            cos(t * 1.28) * 0.019
          ) * gust;

          vec2 q1 = p - windShift;
          float along1 = q1.x * 0.82 + q1.y * 0.57;
          float across1 = -q1.x * 0.57 + q1.y * 0.82;
          float blade1 = sin(across1 * 56.0 + sin(along1 * 15.0 + t * 0.92) * 1.7 - t * 1.28)
                       * cos(along1 * 18.5 - t * 0.76);

          vec2 q2 = p - windShift * 1.35;
          float along2 = q2.x * 0.60 + q2.y * 0.80;
          float across2 = -q2.x * 0.80 + q2.y * 0.60;
          float blade2 = sin(across2 * 38.0 + cos(along2 * 12.0 - t * 0.66) * 1.5 + t * 0.96)
                       * sin(along2 * 14.0 + t * 0.56 + 1.1);

          float gobo = (blade1 * 0.58 + blade2 * 0.42) * intro;
          float canopyReach = 0.62 + 0.38 * smoothstep(0.86, 0.64, uv.x);
          float shadowSig = clamp(bakedDelta * 0.94 + gobo * 0.160 * canopyReach, -0.30, 0.26) * shadowRecv;

          if (shadowSig < 0.0) {
            col *= mix(vec3(1.0), vec3(0.760, 0.790, 0.852), clamp(-shadowSig * 3.85, 0.0, 1.0));
          } else {
            col *= mix(vec3(1.0), vec3(1.142, 1.102, 1.034), clamp(shadowSig * 3.65, 0.0, 1.0));
          }
        }

        // Subtle dawn sun-star shimmer on the floating Q dot rim
        vec2 glintDelta = vec2((uv.x - 0.768) * 1.7768, uv.y - 0.497);
        float glintMask = smoothstep(0.030, 0.0, length(glintDelta));
        if (glintMask > 0.001) {
          col += vec3(0.080, 0.056, 0.020) * glintMask * (0.5 + 0.5 * sin(t * 1.28 + 0.4)) * gust;
        }

        // Water wave-crest dawn shimmer & golden reflection sparkle
        if (water > 0.02 && intro > 0.001) {
          float goldRefl = smoothstep(0.36, 0.86, col.r) * smoothstep(0.02, 0.20, col.r - col.b);
          float riverSheen = 0.027 * smoothstep(0.14, 0.45, uv.x);
          col += vec3(riverSheen, riverSheen * 1.02, riverSheen * 0.96) * crest * shore * (0.38 + 0.62 * fg) * intro;
          float sparkle = pow(max(0.0, crest), 2.05) * goldRefl * shore * intro;
          col += vec3(0.125, 0.092, 0.040) * sparkle;
        }

        gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
      }
    `;

    function compile(type, src) {
      const sh = gl.createShader(type);
      if (!sh) return null;
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        gl.deleteShader(sh);
        return null;
      }
      return sh;
    }

    function makeTexture(unit, image, rawData) {
      const tex = gl.createTexture();
      if (!tex) return null;
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      if (gl.UNPACK_COLORSPACE_CONVERSION_WEBGL) {
        gl.pixelStorei(
          gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,
          rawData ? gl.NONE : gl.BROWSER_DEFAULT_WEBGL,
        );
      }
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      return tex;
    }

    let uUvOffsetLoc = null;
    let uUvScaleLoc = null;
    let uTimeLoc = null;
    let imagesLoaded = false;
    let ready = false;
    let contextLost = false;
    let rafId = 0;
    let inView = true;
    const startMs = performance.now();

    function stopLoop() {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
    }

    function buildGpuPipeline() {
      if (gl.isContextLost()) return false;
      const vs = compile(gl.VERTEX_SHADER, vertSrc);
      const fs = compile(gl.FRAGMENT_SHADER, fragSrc);
      if (!vs || !fs) return false;

      const prog = gl.createProgram();
      if (!prog) return false;
      gl.attachShader(prog, vs);
      gl.attachShader(prog, fs);
      gl.linkProgram(prog);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
        gl.deleteProgram(prog);
        return false;
      }
      gl.useProgram(prog);

      const quad = gl.createBuffer();
      if (!quad) return false;
      gl.bindBuffer(gl.ARRAY_BUFFER, quad);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
      const aPos = gl.getAttribLocation(prog, 'aPos');
      gl.enableVertexAttribArray(aPos);
      gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

      const uImageLoc = gl.getUniformLocation(prog, 'uImage');
      const uMaskLoc = gl.getUniformLocation(prog, 'uMask');
      uUvOffsetLoc = gl.getUniformLocation(prog, 'uUvOffset');
      uUvScaleLoc = gl.getUniformLocation(prog, 'uUvScale');
      uTimeLoc = gl.getUniformLocation(prog, 'uTime');

      if (!makeTexture(0, sourceImg, false) || !makeTexture(1, maskImg, true)) return false;
      gl.uniform1i(uImageLoc, 0);
      gl.uniform1i(uMaskLoc, 1);
      return true;
    }

    function syncGeometry() {
      const w = sourceImg.clientWidth;
      const h = sourceImg.clientHeight;
      if (!w || !h) return false;

      canvas.style.left = sourceImg.offsetLeft + 'px';
      canvas.style.top = sourceImg.offsetTop + 'px';
      canvas.style.width = w + 'px';
      canvas.style.height = h + 'px';

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const pw = Math.max(1, Math.round(w * dpr));
      const ph = Math.max(1, Math.round(h * dpr));
      if (canvas.width !== pw || canvas.height !== ph) {
        canvas.width = pw;
        canvas.height = ph;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);

      const posRaw = (getComputedStyle(sourceImg).objectPosition || '75% 50%').trim().split(/\s+/);
      const parsePct = (token, fallback) => {
        if (!token) return fallback;
        if (token === 'left' || token === 'top') return 0;
        if (token === 'center') return 0.5;
        if (token === 'right' || token === 'bottom') return 1;
        const n = parseFloat(token);
        return Number.isFinite(n) ? n / 100 : fallback;
      };
      const posX = parsePct(posRaw[0], 0.75);
      const posY = parsePct(posRaw[1], 0.5);

      const imgAspect = (sourceImg.naturalWidth || 1672) / (sourceImg.naturalHeight || 941);
      const boxAspect = w / h;
      let scaleU = 1,
        scaleV = 1,
        offU = 0,
        offV = 0;
      if (boxAspect > imgAspect) {
        scaleV = imgAspect / boxAspect;
        offV = (1 - scaleV) * posY;
      } else {
        scaleU = boxAspect / imgAspect;
        offU = (1 - scaleU) * posX;
      }
      gl.uniform2f(uUvOffsetLoc, offU, offV);
      gl.uniform2f(uUvScaleLoc, scaleU, scaleV);
      return true;
    }

    function shouldAnimate() {
      return ready && !contextLost && !reduceQuery.matches && inView && !document.hidden && !primary.hidden;
    }

    function renderFrame(nowMs) {
      if (!ready || contextLost || reduceQuery.matches || gl.isContextLost()) return false;
      if (!syncGeometry()) return false;
      gl.uniform1f(uTimeLoc, (nowMs - startMs) * 0.001);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
      return true;
    }

    function tick(nowMs) {
      rafId = 0;
      if (!shouldAnimate()) return;
      renderFrame(nowMs);
      if (shouldAnimate() && !rafId) {
        rafId = requestAnimationFrame(tick);
      }
    }

    function updateLoop() {
      if (!ready || contextLost || reduceQuery.matches) {
        stopLoop();
        canvas.classList.remove('ready');
        return;
      }
      canvas.classList.add('ready');
      if (!shouldAnimate()) {
        stopLoop();
        return;
      }
      if (!rafId) {
        rafId = requestAnimationFrame(tick);
      }
    }

    canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      contextLost = true;
      ready = false;
      stopLoop();
      canvas.classList.remove('ready');
    });

    canvas.addEventListener('webglcontextrestored', () => {
      contextLost = false;
      if (imagesLoaded && buildGpuPipeline()) {
        ready = true;
        renderFrame(performance.now());
        updateLoop();
      } else {
        ready = false;
        stopLoop();
        canvas.classList.remove('ready');
      }
    });

    const waitImg = (el) =>
      el.complete && el.naturalWidth > 0
        ? Promise.resolve(el)
        : new Promise((resolve, reject) => {
            el.addEventListener('load', () => resolve(el), { once: true });
            el.addEventListener('error', reject, { once: true });
          });

    const maskImg = new Image();
    maskImg.decoding = 'async';
    maskImg.src = '/assets/agentorg/quukk-river-motion-mask.png';

    Promise.all([waitImg(sourceImg), waitImg(maskImg)])
      .then(() => {
        imagesLoaded = true;
        if (!contextLost && buildGpuPipeline()) {
          ready = true;
          renderFrame(performance.now());
          updateLoop();
        } else if (!contextLost) {
          canvas.remove();
        }
      })
      .catch(() => {
        stopLoop();
        canvas.remove();
      });

    const io = new IntersectionObserver(
      (entries) => {
        inView = entries.some((e) => e.isIntersecting);
        updateLoop();
      },
      { threshold: 0.01 },
    );
    io.observe(hero);

    const ro = new ResizeObserver(() => {
      if (ready && !contextLost && !reduceQuery.matches) {
        renderFrame(performance.now());
        updateLoop();
      }
    });
    ro.observe(hero);
    ro.observe(sourceImg);

    document.addEventListener('visibilitychange', updateLoop);
    window.addEventListener('hashchange', () => setTimeout(updateLoop, 0));
    reduceQuery.addEventListener?.('change', updateLoop);
  }

  initHeroMotion();
})();
