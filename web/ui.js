/*
 * AMO Monitor — gallery UI: family filters, search, theme swatches and the
 * live-scaled thumbnails for every structural design. Reads/writes app state
 * through `window.AMO_APP` and never owns persisted data itself.
 */
(function () {
  'use strict';

  const AMO = window.AMO;
  const U = window.AMOU;
  const esc = U.esc;

  const app = () => window.AMO_APP;

  const els = {};
  let searchTimer = null;
  let renaming = null;        // entry id whose card shows the inline rename field
  let renameDraft = '';
  let lastFitWidth = 0;

  const FAMILY_ORDER = ['themes', 'original', 'layout-lab', 'ticker-strip', 'curated'];
  const GROUP_INFO = {
    themes: {
      title: 'Themes', blurb: '20 dark palettes. Preview or apply a theme to re-colour the layout that is active right now.',
    },
    original: {
      title: 'Original Layouts', blurb: 'The 10 foundation layouts — choose how the live data is arranged.',
    },
    'layout-lab': {
      title: 'Layout Lab', blurb: '36 structural experiments, from gauges and rails to compact grids and terminal views.',
    },
    'ticker-strip': {
      title: 'Ticker Strip', blurb: '21 single-line styles: one horizontal line, clear gaps, no stacked cards, sideways scroll on narrow screens.',
    },
    curated: {
      title: 'Curated Pairs', blurb: '20 named palette × layout pairings that complete the 107-entry gallery without removing any source design.',
    },
  };

  function $(id) { return document.getElementById(id); }

  function cache() {
    els.galleryGroups = $('galleryGroups');
    els.familyChips = $('familyChips');
    els.searchInput = $('searchInput');
    els.searchClear = $('searchClear');
    els.galleryCount = $('galleryCount');
  }

  // ---------------------------------------------------------------------
  // Palette + search helpers
  // ---------------------------------------------------------------------
  function paletteInfo(entry) {
    const a = app();
    if (entry.family === 'themes') {
      return { name: entry.name, themeId: entry.id, overridden: true, dot: entry.palette.accent };
    }
    const override = a.entryThemeId(entry);
    const theme = AMO.themesById[override || a.state.selectedTheme] || AMO.themesById[AMO.defaults.themeId];
    return { name: theme.name, themeId: theme.id, overridden: !!override, dot: theme.palette.accent };
  }

  function haystack(entry) {
    const a = app();
    const pal = paletteInfo(entry);
    return [
      entry.name, a.customNameOf(entry), entry.id, entry.description, entry.familyLabel,
      entry.family, entry.kind || '', entry.render || '', entry.baseName || '', entry.baseDescription || '',
      (entry.options && entry.options.variant) || '', pal.name, pal.themeId,
    ].join(' ').toLowerCase();
  }

  function matchesQuery(entry, query) {
    if (!query) return true;
    const hay = haystack(entry);
    return query.toLowerCase().split(/\s+/).filter(Boolean).every((token) => hay.indexOf(token) !== -1);
  }

  function visibleEntries(family) {
    const a = app();
    return AMO.entries.filter((entry) => entry.family === family
      && (a.state.filter === 'all' || a.state.filter === family)
      && matchesQuery(entry, a.state.query));
  }

  // ---------------------------------------------------------------------
  // Cards
  // ---------------------------------------------------------------------
  function badge(kind, text) {
    return '<span class="card-badge is-' + kind + '">' + (kind === 'preview' ? '<i></i>' : '') + esc(text) + '</span>';
  }

  function nameBlock(entry, target) {
    const custom = target.customName;
    return '<div class="card-title-row">'
      + '<h4 class="card-title" title="' + esc(custom ? 'Original design: ' + entry.name : entry.name) + '">' + esc(custom || entry.name) + '</h4>'
      + (custom ? '<span class="card-orig">' + esc(entry.name) + '</span>' : '')
      + '</div>';
  }

  function paletteChip(entry, pal) {
    return '<span class="palette-chip" title="Palette: ' + esc(pal.name) + '"><i style="background:' + esc(pal.dot) + '"></i>'
      + esc(pal.name) + (pal.overridden && entry.family !== 'themes' ? ' <em>fixed</em>' : '') + '</span>';
  }

  function actionButton(action, label, cls, disabled, title) {
    return '<button type="button" class="card-btn ' + cls + '" data-action="' + action + '"'
      + (disabled ? ' disabled' : '') + (title ? ' title="' + esc(title) + '"' : '') + '>' + esc(label) + '</button>';
  }

  function renameField(entry, target) {
    return '<div class="card-rename">'
      + '<input type="text" class="rename-input" data-rename-input maxlength="40" autocomplete="off" spellcheck="false"'
      + ' aria-label="Custom name for ' + esc(entry.name) + '" placeholder="Custom name…" value="' + esc(renameDraft) + '">'
      + '<button type="button" class="card-btn is-primary" data-action="rename-save">Save</button>'
      + '<button type="button" class="card-btn" data-action="rename-cancel" aria-label="Cancel rename">Cancel</button>'
      + '</div>';
  }

  function layoutCard(entry) {
    const a = app();
    const state = a.state;
    const pal = paletteInfo(entry);
    const palette = a.paletteForEntry(entry);
    const custom = a.customNameOf(entry);
    const active = state.selectedEntryId === entry.id;
    const previewing = !!(state.preview && state.preview.entryId === entry.id);
    const pre = a.displayName(entry);
    const thumbW = entry.inline ? 1560 : (entry.narrow ? 760 : 1080);
    const widget = a.renderWidgetHTML(entry, palette, custom);
    const cls = ['card', 'card--layout', 'card--' + entry.family];
    if (entry.inline) cls.push('card--wide');
    if (entry.narrow) cls.push('card--narrow');
    if (active) cls.push('is-active');
    if (previewing) cls.push('is-previewing');

    return '<article class="' + cls.join(' ') + '" data-id="' + esc(entry.id) + '" data-family="' + esc(entry.family) + '">'
      + '<div class="card-thumb-wrap">'
      + '<div class="thumb" aria-hidden="true"><div class="thumb-inner" data-thumb-w="' + thumbW + '" style="width:' + thumbW + 'px">' + widget + '</div></div>'
      + (previewing ? badge('preview', 'Previewing') : (active ? badge('active', 'Applied') : ''))
      + '</div>'
      + '<div class="card-body">'
      + nameBlock(entry, { customName: active || previewing ? custom : '' })
      + '<p class="card-desc">' + esc(entry.description) + '</p>'
      + '<div class="card-meta"><span class="card-family">' + esc(entry.familyLabel) + '</span>' + paletteChip(entry, pal) + '</div>'
      + '</div>'
      + '<div class="card-foot">'
      + (renaming === entry.id ? renameField(entry, { customName: custom })
        : '<div class="card-actions">'
          + actionButton('preview', previewing ? 'Previewing' : 'Preview', 'is-preview', active && !previewing, active && !previewing ? 'This design is already applied' : 'Show ' + pre + ' in the preview panel')
          + actionButton('apply', active && !previewing ? 'Applied' : (entry.kind === 'curated' ? 'Apply pair' : 'Apply'), 'is-apply', active && !previewing, 'Apply ' + pre)
          + actionButton('rename', 'Rename', 'is-ghost', false, 'Give ' + pre + ' a custom name')
          + '</div>')
      + '</div>'
      + '</article>';
  }

  function themeCard(entry) {
    const a = app();
    const state = a.state;
    const p = entry.palette;
    const custom = a.customNameOf(entry);
    const pre = a.displayName(entry);
    const active = state.selectedTheme === entry.id;
    const previewing = !!(state.preview && state.preview.entryId === entry.id);
    const cls = ['card', 'card--theme'];
    if (active) cls.push('is-active');
    if (previewing) cls.push('is-previewing');
    const keys = ['cpu', 'gpu', 'ram', 'swap', 'net', 'disk', 'power'];
    const swatches = [p.bg, p.surface, p.surface2, p.border, p.text, p.muted, p.accent, p.accent2, p.good, p.cpu, p.gpu, p.ram, p.swap, p.net, p.disk, p.power];
    const activeLayoutName = a.displayName(a.activeEntry());

    return '<article class="' + cls.join(' ') + '" data-id="' + esc(entry.id) + '" data-family="themes">'
      + '<div class="card-thumb-wrap theme-thumb-wrap">'
      + '<div class="theme-swatch" style="background:' + esc(p.bg) + ';border-color:' + esc(p.border) + ';color:' + esc(p.text) + '" aria-hidden="true">'
      + '<div class="ts-panel" style="background:' + esc(p.surface) + ';border-color:' + esc(p.border) + '">'
      + '<div class="ts-line"><span class="ts-online" style="color:' + esc(p.good) + '"><i style="background:' + esc(p.good) + '"></i>ONLINE</span>'
      + '<span class="ts-k" style="color:' + esc(p.muted) + '">CPU</span><b style="color:' + esc(p.cpu) + '">50%</b>'
      + '<span class="ts-k" style="color:' + esc(p.muted) + '">GPU</span><b style="color:' + esc(p.gpu) + '">99%</b>'
      + '<span class="ts-k" style="color:' + esc(p.muted) + '">RAM</span><b style="color:' + esc(p.ram) + '">75%</b></div>'
      + '<div class="ts-bars">' + keys.map((k) => '<i style="background:' + esc(p[k]) + '"></i>').join('') + '</div>'
      + '<div class="ts-foot" style="color:' + esc(p.muted) + '"><span style="color:' + esc(p.accent) + '">' + esc(pre) + '</span><span>on ' + esc(activeLayoutName) + '</span></div>'
      + '</div>'
      + '<div class="ts-dots">' + swatches.map((c) => '<i style="background:' + esc(c) + '"></i>').join('') + '</div>'
      + '</div>'
      + (previewing ? badge('preview', 'Previewing') : (active ? badge('active', 'Applied palette') : ''))
      + '</div>'
      + '<div class="card-body">'
      + nameBlock(entry, { customName: active || previewing ? custom : '' })
      + '<p class="card-desc">' + esc(entry.description) + ' palette · applied to whichever layout is active.</p>'
      + '<div class="card-meta"><span class="card-family">Theme</span>'
      + '<span class="palette-chip"><i style="background:' + esc(p.accent) + '"></i>' + esc(entry.name) + '</span></div>'
      + '</div>'
      + '<div class="card-foot">'
      + (renaming === entry.id ? renameField(entry, { customName: custom })
        : '<div class="card-actions">'
          + actionButton('preview', previewing ? 'Previewing' : 'Preview theme', 'is-preview', active && !previewing, active && !previewing ? 'This palette is already applied' : 'Preview ' + pre + ' on ' + activeLayoutName)
          + actionButton('apply', active && !previewing ? 'Palette applied' : 'Apply theme', 'is-apply', active && !previewing, 'Apply ' + pre + ' to ' + activeLayoutName)
          + actionButton('rename', 'Rename', 'is-ghost', false, 'Give ' + pre + ' a custom name')
          + '</div>')
      + '</div>'
      + '</article>';
  }

  function cardFor(entry) {
    return entry.family === 'themes' ? themeCard(entry) : layoutCard(entry);
  }

  // ---------------------------------------------------------------------
  // Filters + rendering
  // ---------------------------------------------------------------------
  function familyCounts() {
    const counts = { all: AMO.entries.length };
    AMO.families.forEach((f) => { if (f.id !== 'all') counts[f.id] = 0; });
    AMO.entries.forEach((e) => { counts[e.family] = (counts[e.family] || 0) + 1; });
    return counts;
  }

  function renderChips() {
    const a = app();
    const counts = familyCounts();
    els.familyChips.innerHTML = AMO.families.map((f) => {
      const active = a.state.filter === f.id;
      return '<button type="button" class="family-chip' + (active ? ' is-active' : '') + '" data-family="' + esc(f.id) + '" aria-pressed="' + active + '">'
        + esc(f.label) + '<span class="chip-count">' + counts[f.id] + '</span></button>';
    }).join('');
  }

  function syncFilters() {
    const a = app();
    if (!els.searchInput) return;
    els.searchInput.value = a.state.query || '';
    els.searchClear.hidden = !a.state.query;
    renderChips();
  }

  function fitThumbs(scope) {
    const root = scope || els.galleryGroups;
    if (!root) return;
    const thumbs = Array.prototype.slice.call(root.querySelectorAll('.thumb'));
    if (!thumbs.length) return;
    // Read first, then write, to avoid layout thrash.
    const widths = thumbs.map((t) => t.clientWidth);
    const info = thumbs.map((t) => {
      const inner = t.firstElementChild;
      const widget = inner && inner.firstElementChild;
      let w = Number(inner && inner.dataset.thumbW) || 1080;
      if (widget && widget.getAttribute('data-flow') === 'inline') {
        // Inline tickers size to their content; widen the capture box so the
        // whole single-line strip is visible in the thumbnail instead of clipped.
        const needed = Math.ceil(widget.scrollWidth);
        if (needed > w + 2) { inner.style.width = needed + 'px'; w = needed; }
      }
      return { t, inner, w };
    });
    info.forEach((item, i) => {
      const avail = widths[i];
      if (!avail || !item.inner) return;
      const scale = avail / item.w;
      item.inner.style.transform = 'scale(' + scale + ')';
      item.t.style.height = Math.max(24, Math.round(item.inner.offsetHeight * scale)) + 'px';
    });
  }

  function renderGallery() {
    const a = app();
    if (!els.galleryGroups) return;
    const state = a.state;
    const parts = [];
    let shown = 0;

    FAMILY_ORDER.forEach((family) => {
      if (state.filter !== 'all' && state.filter !== family) return;
      const list = visibleEntries(family);
      if (!list.length) return;
      shown += list.length;
      const info = GROUP_INFO[family];
      const customCount = list.filter((e) => a.customNameOf(e)).length;
      parts.push('<section class="gallery-group gallery-group--' + family + '" data-family="' + family + '" aria-labelledby="group-' + family + '">'
        + '<div class="group-head"><div class="group-title-wrap">'
        + '<h3 id="group-' + family + '" class="group-title">' + esc(info.title) + '<span class="group-count">' + list.length + (list.length !== familyCounts()[family] ? ' / ' + familyCounts()[family] : '') + '</span></h3>'
        + '<p class="group-blurb">' + esc(info.blurb) + '</p></div>'
        + (customCount ? '<span class="group-custom">' + customCount + ' renamed</span>' : '')
        + '</div>'
        + '<div class="card-grid card-grid--' + family + '">' + list.map(cardFor).join('') + '</div>'
        + '</section>');
    });

    if (!parts.length) {
      parts.push('<div class="empty-state"><div class="empty-icon" aria-hidden="true">'
        + '<svg viewBox="0 0 32 32" width="30" height="30" fill="none"><circle cx="14" cy="14" r="8" stroke="currentColor" stroke-width="2"/><path d="m20.5 20.5 5 5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></div>'
        + '<h3>No designs match those filters</h3>'
        + '<p>Try a different word, or clear the search and family filter to see all ' + AMO.entries.length + ' designs.</p>'
        + '<button type="button" class="primary-btn" data-action="clear-filters">Clear search and filters</button></div>');
    }

    els.galleryGroups.innerHTML = parts.join('');

    const total = AMO.entries.length;
    if (state.query) {
      els.galleryCount.textContent = 'Showing ' + shown + ' of ' + total + ' designs for “' + state.query + '”';
    } else if (state.filter !== 'all') {
      els.galleryCount.textContent = 'Showing ' + shown + ' of ' + total + ' designs';
    } else {
      els.galleryCount.textContent = 'Showing all ' + total + ' designs';
    }

    fitThumbs();
    lastFitWidth = els.galleryGroups.clientWidth;
  }

  // ---------------------------------------------------------------------
  // Inline rename
  // ---------------------------------------------------------------------
  function focusRenameInput() {
    const input = els.galleryGroups.querySelector('[data-rename-input]');
    if (!input) return;
    try { input.focus({ preventScroll: true }); input.select(); } catch (err) { input.focus(); }
  }

  function startRename(id) {
    const entry = AMO.entriesById[id];
    if (!entry) return;
    const a = app();
    if (entry.family !== 'themes') {
      // Structural designs are renamed from the inspector while previewed,
      // so the custom name is visible inside the actual widget.
      a.previewEntry(id, { rename: true });
      return;
    }
    renaming = id;
    renameDraft = a.customNameOf(entry);
    renderGallery();
    focusRenameInput();
  }

  function saveRename() {
    if (!renaming) return;
    const id = renaming;
    const input = els.galleryGroups.querySelector('[data-rename-input]');
    const value = input ? input.value : renameDraft;
    renaming = null;
    renameDraft = '';
    const saved = app().renameEntry(id, value);
    app().toast(saved ? 'Custom name saved: ' + saved : 'Custom name cleared');
  }

  function cancelRename() {
    renaming = null;
    renameDraft = '';
    renderGallery();
  }

  // ---------------------------------------------------------------------
  // Events
  // ---------------------------------------------------------------------
  function previewFromCard(card) {
    const a = app();
    const id = card.getAttribute('data-id');
    const entry = AMO.entriesById[id];
    if (!entry) return;
    if (entry.family !== 'themes' && a.state.selectedEntryId === id && !a.state.preview) return;
    if (entry.family === 'themes' && a.state.selectedTheme === id && !a.state.preview) return;
    a.previewEntry(id, { scroll: window.innerWidth < 1100 ? true : null });
  }

  function onGalleryClick(ev) {
    const a = app();
    const clearEmpty = ev.target.closest('[data-action="clear-filters"]');
    if (clearEmpty) {
      a.state.query = '';
      a.state.filter = 'all';
      syncFilters();
      renderGallery();
      return;
    }
    const card = ev.target.closest('.card');
    if (!card || !els.galleryGroups.contains(card)) return;
    const id = card.getAttribute('data-id');
    const actionEl = ev.target.closest('[data-action]');
    const action = actionEl ? actionEl.getAttribute('data-action') : null;

    if (ev.target.closest('.card-rename')) return;

    if (!action) {
      if (renaming) return;
      previewFromCard(card);
      return;
    }
    switch (action) {
      case 'preview':
        previewFromCard(card);
        break;
      case 'apply':
        if (renaming) { renaming = null; renameDraft = ''; }
        a.applyEntry(id);
        break;
      case 'rename':
        startRename(id);
        break;
      case 'rename-save':
        saveRename();
        break;
      case 'rename-cancel':
        cancelRename();
        break;
      default: break;
    }
  }

  function onGalleryInput(ev) {
    if (ev.target.matches('[data-rename-input]')) renameDraft = ev.target.value;
  }

  function onGalleryKeydown(ev) {
    if (ev.target.matches('[data-rename-input]')) {
      if (ev.key === 'Enter') { ev.preventDefault(); saveRename(); }
      else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); cancelRename(); }
    }
  }

  function onSearchInput() {
    const a = app();
    a.state.query = els.searchInput.value.trim();
    els.searchClear.hidden = !els.searchInput.value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(renderGallery, 90);
  }

  function clearSearch() {
    const a = app();
    els.searchInput.value = '';
    a.state.query = '';
    els.searchClear.hidden = true;
    renderGallery();
    els.searchInput.focus();
  }

  function onGlobalKeydown(ev) {
    const a = app();
    if (ev.key === '/' && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
      const t = ev.target;
      const tag = t && t.tagName ? t.tagName.toLowerCase() : '';
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || (t && t.isContentEditable)) return;
      const popover = document.getElementById('sourcePopover');
      if (popover && !popover.hidden) return;
      ev.preventDefault();
      els.searchInput.focus();
      els.searchInput.select();
    } else if (ev.key === 'Escape' && document.activeElement === els.searchInput && els.searchInput.value) {
      clearSearch();
    }
  }

  function debounce(fn, ms) {
    let timer = null;
    return function () {
      clearTimeout(timer);
      timer = setTimeout(fn, ms);
    };
  }

  function onResize() {
    if (!els.galleryGroups) return;
    if (els.galleryGroups.clientWidth !== lastFitWidth) fitThumbs();
  }

  function init() {
    cache();
    const a = app();
    syncFilters();
    renderGallery();
    els.familyChips.addEventListener('click', (ev) => {
      const chip = ev.target.closest('.family-chip');
      if (!chip) return;
      a.state.filter = chip.getAttribute('data-family');
      syncFilters();
      renderGallery();
    });
    els.searchInput.addEventListener('input', onSearchInput);
    els.searchInput.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape') { ev.preventDefault(); clearSearch(); }
    });
    els.searchClear.addEventListener('click', clearSearch);
    els.galleryGroups.addEventListener('click', onGalleryClick);
    els.galleryGroups.addEventListener('input', onGalleryInput);
    els.galleryGroups.addEventListener('keydown', onGalleryKeydown);
    document.addEventListener('keydown', onGlobalKeydown);
    window.addEventListener('resize', debounce(onResize, 120));
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => fitThumbs()).catch(() => {});
  }

  window.AMO_UI = {
    init,
    renderGallery,
    syncFilters,
    fitThumbs,
    isEditing: function () {
      if (renaming) return true;
      const t = document.activeElement;
      return t === els.searchInput || !!(t && t.matches && t.matches('[data-rename-input]'));
    },
  };
})();
