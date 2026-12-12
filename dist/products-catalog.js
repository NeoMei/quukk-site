(() => {
  const isEnglish = document.documentElement.lang.startsWith('en');
  const menuLabels = isEnglish
    ? { open: 'Open navigation menu', close: 'Close navigation menu' }
    : { open: '打开导航菜单', close: '关闭导航菜单' };

  const menuButton = document.querySelector('.menu-toggle');
  const navigation = document.querySelector('#main-nav');

  function closeMenu() {
    if (!menuButton || !navigation) return;
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.setAttribute('aria-label', menuLabels.open);
    navigation.classList.remove('open');
  }

  if (menuButton && navigation) {
    menuButton.addEventListener('click', () => {
      const open = menuButton.getAttribute('aria-expanded') !== 'true';
      menuButton.setAttribute('aria-expanded', String(open));
      menuButton.setAttribute('aria-label', open ? menuLabels.close : menuLabels.open);
      navigation.classList.toggle('open', open);
    });
    navigation.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && menuButton.getAttribute('aria-expanded') === 'true') {
        closeMenu();
        menuButton.focus();
      }
    });
    document.addEventListener('click', event => {
      if (!event.target.closest('.site-header')) closeMenu();
    });
  }

  const yearEl = document.querySelector('#year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  // Progressive enhancement: Category / Partner filters & keyword search
  const filterButtons = [...document.querySelectorAll('[data-filter]')];
  const cards = [...document.querySelectorAll('[data-product-card]')];
  const sections = [...document.querySelectorAll('[data-catalog-section]')];
  const searchInput = document.querySelector('#catalog-search');
  const emptyNotice = document.querySelector('#catalog-empty');
  const resetButton = document.querySelector('#catalog-reset');

  let activeFilter = 'all';
  const params = new URLSearchParams(window.location.search);
  const initialFilter = params.get('filter');
  if (initialFilter && filterButtons.some(btn => btn.dataset.filter === initialFilter)) {
    activeFilter = initialFilter;
  }

  function applyFilters() {
    const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
    let visibleTotal = 0;

    filterButtons.forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.dataset.filter === activeFilter));
    });

    cards.forEach(card => {
      const cat = card.dataset.category || '';
      const isPartner = card.dataset.partner === 'true';
      const haystack = card.dataset.search || '';
      const matchesFilter =
        activeFilter === 'all' ||
        (activeFilter === 'partner' ? isPartner : cat === activeFilter);
      const matchesQuery = !query || haystack.includes(query);
      const show = matchesFilter && matchesQuery;
      card.hidden = !show;
      if (show) visibleTotal += 1;
    });

    sections.forEach(section => {
      const hasVisible = [...section.querySelectorAll('[data-product-card]')].some(card => !card.hidden);
      section.hidden = !hasVisible;
    });

    if (emptyNotice) {
      emptyNotice.hidden = visibleTotal > 0;
    }
  }

  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      activeFilter = btn.dataset.filter || 'all';
      applyFilters();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyFilters);
  }

  if (resetButton) {
    resetButton.addEventListener('click', () => {
      activeFilter = 'all';
      if (searchInput) searchInput.value = '';
      applyFilters();
    });
  }

  applyFilters();

  // Progressive enhancement: 1-click Copy URL buttons for distributors
  if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
    document.querySelectorAll('[data-copy-url]').forEach(btn => {
      btn.hidden = false;
      btn.addEventListener('click', () => {
        const url = btn.dataset.copyUrl;
        if (!url) return;
        navigator.clipboard.writeText(url).then(() => {
          btn.dataset.copied = 'true';
          btn.textContent = btn.dataset.labelCopied || (isEnglish ? 'Copied' : '已复制');
          setTimeout(() => {
            btn.dataset.copied = 'false';
            btn.textContent = btn.dataset.labelDefault || (isEnglish ? 'Copy URL' : '复制网址');
          }, 1800);
        }).catch(() => {});
      });
    });
  }

  // Full-size screenshot modal viewer
  const imageViewer = document.querySelector('.image-viewer');
  const viewerImage = document.querySelector('#viewer-image');
  let imageTrigger = null;
  if (imageViewer && viewerImage) {
    document.querySelectorAll('.screenshot-open').forEach(button => {
      button.addEventListener('click', () => {
        imageTrigger = button;
        viewerImage.src = button.dataset.fullImage || '';
        viewerImage.alt = button.dataset.imageTitle || '';
        const titleNode = document.querySelector('#image-viewer-title');
        if (titleNode) titleNode.textContent = button.dataset.imageTitle || '';
        imageViewer.showModal();
        const scroller = imageViewer.querySelector('.viewer-scroll');
        if (scroller) scroller.scrollTo(0, 0);
        document.body.classList.add('viewer-active');
      });
    });
    const closeBtn = imageViewer.querySelector('.viewer-close');
    if (closeBtn) closeBtn.addEventListener('click', () => imageViewer.close());
    imageViewer.addEventListener('click', event => {
      if (event.target === imageViewer) imageViewer.close();
    });
    imageViewer.addEventListener('close', () => {
      document.body.classList.remove('viewer-active');
      imageTrigger?.focus();
    });
  }
})();
