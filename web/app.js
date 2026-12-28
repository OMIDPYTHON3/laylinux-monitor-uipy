/*
 * AMO Monitor — Widget Studio core.
 * Owns persisted choices, preview/apply transitions, preview/demo + live
 * data modes and the widget preview. The gallery UI lives in ui.js.
 */
(function () {
  'use strict';

  const AMO = window.AMO;
  const U = window.AMOU;
  const RENDER = window.AMO_RENDER || {};
  const STORAGE_KEY = 'amo-monitor.widget.v1';
  const API_BASE_KEY = 'amo-monitor.apiBase';
  const TOKEN_KEY = 'amo-monitor.apiToken';
  const MAX_NAME = 40;

  const state = {
    selectedTheme: AMO.defaults.themeId,
    selectedEntryId: AMO.defaults.entryId,
    customNames: {},
    preview: null,
    filter: 'all',
    query: '',
    mode: 'preview',
    data: null,
    liveData: null,
    live: { base: '', token: '', connected: false, failures: 0, autoTried: false },
  };

  const els = {};
  let pollTimer = null;
  let pollTicks = 0;
  let toastTimer = null;
  let galleryNameTimer = null;
  let nameSavedTimer = null;
  let connecting = false;

  function $(id) { return document.getElementById(id); }
  function cacheEls() {
    ['previewPanel', 'widgetViewport', 'widgetStage', 'previewEyebrow', 'dataBadge', 'previewTitle', 'previewFamily',
      'previewState', 'previewPalette', 'cancelPreview', 'applyPreview', 'customNameInput', 'customNameLabel', 'nameSaved',
      'previewSourceMeta', 'modeLive', 'modePreview', 'liveModeDot', 'sourceBtn', 'sourcePopover', 'closeSource',
      'sourceForm', 'sourceMessage', 'apiBaseInput', 'apiTokenInput', 'connectBtn', 'savedChip', 'toast', 'resetBtn'
    ].forEach((id) => { els[id] = $(id); });
  }

  // ---------------------------------------------------------------------
  // Persistence
  // ---------------------------------------------------------------------
  function loadState() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
      if (raw && typeof raw === 'object') {
        if (typeof raw.selectedTheme === 'string' && AMO.themesById[raw.selectedTheme]) state.selectedTheme = raw.selectedTheme;
        const entry = AMO.entriesById[raw.selectedEntryId];
        if (entry && entry.kind !== 'theme') state.selectedEntryId = raw.selectedEntryId;
        if (raw.customNames && typeof raw.customNames === 'object') {
          Object.keys(raw.customNames).forEach((id) => {
            if (!AMO.entriesById[id]) return;
            const val = cleanName(raw.customNames[id]);
            if (val) state.customNames[id] = val;
          });
        }
      }
    } catch (err) { /* storage may be unavailable — defaults still work */ }
    if (!AMO.entriesById[state.selectedTheme]) state.selectedTheme = AMO.defaults.themeId;
    const active = AMO.entriesById[state.selectedEntryId];
    if (!active || active.kind === 'theme') state.selectedEntryId = AMO.defaults.entryId;
    try {
      const savedBase = localStorage.getItem(API_BASE_KEY);
      if (savedBase) state.live.base = savedBase;
      const savedToken = sessionStorage.getItem(TOKEN_KEY);
      if (savedToken) state.live.token = savedToken;
    } catch (err) { /* ignore */ }
    if (!state.live.base) state.live.base = defaultBase();
  }

  function cleanName(value) {
    return String(value == null ? '' : value)
      .replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim().slice(0, MAX_NAME);
  }
  function customNameOf(entry) { return (entry && state.customNames[entry.id]) || ''; }
  function displayName(entry) { return entry ? (customNameOf(entry) || entry.name) : ''; }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        version: 1,
        selectedTheme: state.selectedTheme,
        selectedEntryId: state.selectedEntryId,
        customNames: state.customNames,
      }));
    } catch (err) { /* ignore quota / privacy mode errors */ }
    if (els.savedChip) {
      els.savedChip.classList.remove('is-flash');
      void els.savedChip.offsetWidth;
      els.savedChip.classList.add('is-flash');
    }
  }

  // ---------------------------------------------------------------------
  // Design resolution
  // ---------------------------------------------------------------------
  function activeEntry() { return AMO.entriesById[state.selectedEntryId] || AMO.entriesById[AMO.defaults.entryId]; }
  function themeOf(id) { return AMO.themesById[id] || AMO.themesById[AMO.defaults.themeId]; }
  function themeNameOf(id) {
    const entry = AMO.entriesById[id];
    return (entry && (customNameOf(entry) || entry.name)) || themeOf(id).name;
  }
  function entryThemeId(entry) {
    if (!entry) return null;
    if (entry.paletteId && AMO.themesById[entry.paletteId]) return entry.paletteId;
    if (entry.themeId && AMO.themesById[entry.themeId]) return entry.themeId;
    return null;
  }
  function currentData() { return state.mode === 'live' && state.liveData ? state.liveData : state.data; }

  function resolveView() {
    const active = activeEntry();
    const p = state.preview ? AMO.entriesById[state.preview.entryId] : null;
    if (p && p.family === 'themes') {
      return {
        target: p, layout: active, palette: p.palette, themeName: displayName(p), paletteThemeId: p.id,
        nameTarget: p, widgetName: customNameOf(active), isTheme: true, previewing: p.id !== state.selectedTheme,
      };
    }
    if (p) {
      const override = entryThemeId(p);
      const themeId = override || state.selectedTheme;
      const theme = themeOf(themeId);
      return {
        target: p, layout: p, palette: theme.palette, themeName: themeNameOf(themeId), paletteThemeId: themeId,
        nameTarget: p, widgetName: customNameOf(p), isTheme: false,
        previewing: p.id !== state.selectedEntryId || themeId !== state.selectedTheme,
      };
    }
    const theme = themeOf(state.selectedTheme);
    return {
      target: active, layout: active, palette: theme.palette, themeName: themeNameOf(state.selectedTheme), paletteThemeId: state.selectedTheme,
      nameTarget: active, widgetName: customNameOf(active), isTheme: false, previewing: false,
    };
  }

  function paletteForEntry(entry) {
    if (entry.family === 'themes') return entry.palette;
    const theme = themeOf(entryThemeId(entry) || state.selectedTheme);
    return theme.palette;
  }

  function renderWidgetHTML(entry, palette, ctxName) {
    const fn = RENDER[entry.render];
    if (typeof fn !== 'function') {
      return '<div class="widget-missing">No renderer registered for ' + U.esc(entry.name) + '</div>';
    }
    return fn(entry, palette, currentData(), { name: ctxName || '' });
  }

  // ---------------------------------------------------------------------
  // Preview rendering
  // ---------------------------------------------------------------------
  function renderPreview(opts) {
    opts = opts || {};
    const view = resolveView();
    const data = currentData();
    const pal = view.palette;

    els.widgetStage.innerHTML = renderWidgetHTML(view.layout, pal, view.widgetName);
    els.widgetViewport.classList.toggle('is-inline', !!view.layout.inline);
    els.widgetViewport.classList.toggle('is-narrow', !!view.layout.narrow);
    els.widgetViewport.style.setProperty('--pv-bg', pal.bg);
    els.widgetViewport.style.setProperty('--pv-bg2', pal.bg2);
    els.widgetViewport.style.setProperty('--pv-accent', pal.accent);
    els.widgetViewport.style.setProperty('--pv-accent2', pal.accent2);
    els.previewPanel.classList.toggle('is-previewing', view.previewing);

    els.previewEyebrow.textContent = view.previewing ? 'Previewing — not applied' : 'Active design';
    els.previewEyebrow.classList.toggle('is-live-preview', view.previewing);

    const isLive = state.mode === 'live';
    els.dataBadge.textContent = isLive ? (data.status === 'ONLINE' ? 'Live data' : 'Live · reconnecting') : 'Sample data · preview only';
    els.dataBadge.className = 'data-badge ' + (isLive ? (data.status === 'ONLINE' ? 'is-live' : 'is-warn') : 'is-preview');

    const target = view.target;
    const custom = customNameOf(target);
    els.previewTitle.textContent = custom || target.name;
    els.previewTitle.title = custom ? 'Original design: ' + target.name : '';
    els.previewFamily.textContent = target.familyLabel;
    els.previewState.textContent = view.previewing ? 'Preview only' : (view.isTheme ? 'Theme applied' : 'Applied');
    els.previewState.className = 'chip chip-state ' + (view.previewing ? 'is-preview' : 'is-applied');
    els.previewPalette.innerHTML = '<i style="background:' + U.esc(pal.accent) + '"></i>Palette: ' + U.esc(view.themeName);

    els.applyPreview.disabled = !view.previewing;
    els.applyPreview.textContent = view.previewing ? (view.isTheme ? 'Apply theme' : 'Apply design') : (view.isTheme ? 'Theme applied' : 'Applied');
    els.cancelPreview.hidden = !view.previewing;

    els.customNameLabel.textContent = 'Custom name for ' + target.name;
    if (!opts.preserveNameInput || els.customNameInput.dataset.target !== target.id) {
      els.customNameInput.value = custom;
      els.customNameInput.dataset.target = target.id;
    }

    els.previewSourceMeta.textContent = isLive
      ? (data.status === 'ONLINE' ? 'Live snapshot · updated ' + data.updatedLabel : 'Live connection interrupted · retrying')
      : 'Preview snapshot · sample values only';
    els.previewSourceMeta.classList.toggle('is-live', isLive && data.status === 'ONLINE');
  }

  function refreshAll() {
    renderPreview();
    if (window.AMO_UI && typeof window.AMO_UI.renderGallery === 'function') window.AMO_UI.renderGallery();
  }

  function scrollToPreview() {
    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    try { els.previewPanel.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); }
    catch (err) { els.previewPanel.scrollIntoView(); }
  }
  function previewIsVisible() {
    if (!els.previewPanel) return true;
    const r = els.previewPanel.getBoundingClientRect();
    return r.top >= 0 && r.top < window.innerHeight * 0.55;
  }
  function focusNameInput() {
    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    setTimeout(() => {
      try { els.customNameInput.focus({ preventScroll: true }); els.customNameInput.select(); } catch (err) { els.customNameInput.focus(); }
    }, reduce ? 0 : 380);
  }

  // ---------------------------------------------------------------------
  // Preview / apply / rename / reset actions
  // ---------------------------------------------------------------------
  function previewEntry(id, opts) {
    const entry = AMO.entriesById[id];
    if (!entry) return;
    if (entry.kind === 'theme') {
      state.preview = entry.id === state.selectedTheme ? null : { entryId: id };
    } else {
      const themeId = entryThemeId(entry) || state.selectedTheme;
      state.preview = (entry.id === state.selectedEntryId && themeId === state.selectedTheme) ? null : { entryId: id };
    }
    renderPreview();
    if (window.AMO_UI) window.AMO_UI.renderGallery();
    const shouldScroll = opts && opts.scroll != null ? opts.scroll : !previewIsVisible();
    if (shouldScroll) scrollToPreview();
    if (opts && opts.rename) focusNameInput();
  }

  function applyEntry(id, opts) {
    const entry = AMO.entriesById[id];
    if (!entry) return;
    if (entry.kind === 'theme') {
      state.selectedTheme = entry.id;
      state.preview = null;
      saveState();
      refreshAll();
      toast(displayName(entry) + ' palette applied · ' + activeEntry().name + ' layout kept');
    } else {
      state.selectedEntryId = entry.id;
      state.preview = null;
      const override = entryThemeId(entry);
      if (override) state.selectedTheme = override;
      saveState();
      refreshAll();
      toast(displayName(entry) + ' applied');
    }
    if (opts && opts.scroll) scrollToPreview();
  }

  function applyCurrentPreview() {
    if (!state.preview) return;
    applyEntry(state.preview.entryId);
  }

  function cancelPreview() {
    if (!state.preview) return;
    state.preview = null;
    refreshAll();
  }

  function onNameInput() {
    const view = resolveView();
    const target = view.nameTarget;
    const raw = String(els.customNameInput.value || '').replace(/[\u0000-\u001f\u007f]/g, '').slice(0, MAX_NAME);
    if (els.customNameInput.value !== raw) els.customNameInput.value = raw;
    const val = raw.replace(/\s+/g, ' ').trim();
    if (val) state.customNames[target.id] = val; else delete state.customNames[target.id];
    saveState();
    renderPreview({ preserveNameInput: true, keepTarget: true });
    els.nameSaved.textContent = val ? 'Saved' : 'Cleared';
    els.nameSaved.classList.add('is-visible');
    clearTimeout(nameSavedTimer);
    nameSavedTimer = setTimeout(() => els.nameSaved.classList.remove('is-visible'), 1400);
    clearTimeout(galleryNameTimer);
    galleryNameTimer = setTimeout(() => {
      if (window.AMO_UI) window.AMO_UI.renderGallery();
    }, 220);
  }

  function renameEntry(id, value) {
    const entry = AMO.entriesById[id];
    if (!entry) return '';
    const val = cleanName(value);
    if (val) state.customNames[id] = val; else delete state.customNames[id];
    saveState();
    refreshAll();
    return val;
  }

  function resetSaved() {
    state.selectedTheme = AMO.defaults.themeId;
    state.selectedEntryId = AMO.defaults.entryId;
    state.customNames = {};
    state.preview = null;
    state.filter = 'all';
    state.query = '';
    try { localStorage.removeItem(STORAGE_KEY); } catch (err) { /* ignore */ }
    if (window.AMO_UI) window.AMO_UI.syncFilters();
    saveState();
    refreshAll();
    toast('Saved choices reset to Graphite · Classic Ticker');
  }

  // ---------------------------------------------------------------------
  // Preview / live data
  // ---------------------------------------------------------------------
  function defaultBase() {
    if (location.protocol === 'http:' || location.protocol === 'https:') return location.origin;
    return 'http://127.0.0.1:8765';
  }
  function normalizeBase(value) {
    let base = String(value == null ? '' : value).trim();
    if (!base) return '';
    if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(base)) base = 'http://' + base;
    try {
      const url = new URL(base);
      if (url.protocol !== 'http:' && url.protocol !== 'https:') return '';
      return url.origin + url.pathname.replace(/\/+$/, '');
    } catch (err) { return ''; }
  }

  async function requestJSON(url, token, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs || 3500);
    try {
      const headers = {};
      if (token) headers['X-API-Key'] = token;
      const res = await fetch(url, { headers, cache: 'no-store', signal: controller.signal });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return await res.json();
    } finally { clearTimeout(timer); }
  }

  async function connectLive(opts) {
    opts = opts || {};
    const base = normalizeBase(opts.base != null ? opts.base : state.live.base);
    const token = String(opts.token != null ? opts.token : state.live.token || '').trim();
    if (connecting) return false;
    if (!base) {
      if (!opts.auto) { setSourceMessage('Enter a valid http(s) monitor URL.'); openPopover(); }
      return false;
    }
    connecting = true;
    if (!opts.auto) {
      setConnecting(true);
      setSourceMessage('Connecting to ' + base + '…');
    }
    try {
      const health = await requestJSON(base + '/api/v1/health', token, 2500);
      if (!health || health.service !== 'amo-monitor') throw new Error('not an AMO Monitor endpoint');
      const snap = await requestJSON(base + '/api/v1/all', token, 4500);
      if (!snap || !snap.cpu) throw new Error('snapshot missing CPU data');
      state.live.base = base;
      state.live.token = token;
      state.live.connected = true;
      state.live.failures = 0;
      state.liveData = U.mapSnapshot(snap);
      try {
        localStorage.setItem(API_BASE_KEY, base);
        if (token) sessionStorage.setItem(TOKEN_KEY, token); else sessionStorage.removeItem(TOKEN_KEY);
      } catch (err) { /* ignore */ }
      if (!opts.auto) {
        state.mode = 'live';
        startPolling();
        setSourceMessage('Connected · ' + base);
        toast('Live data connected');
        closePopover();
      } else {
        // Auto-detection only marks Live as ready; the studio opens with the
        // handoff sample values in Preview mode until the user picks Live.
        setSourceMessage('Live monitor detected at ' + base + ' — previewing sample values until you switch to Live.');
      }
      updateModeUI();
      refreshAll();
      return true;
    } catch (err) {
      state.live.connected = false;
      if (state.mode === 'live') { state.mode = 'preview'; stopPolling(); refreshAll(); }
      updateModeUI();
      const reason = err && err.name === 'AbortError' ? 'timed out' : (err && err.message ? err.message : 'connection failed');
      if (!opts.auto) {
        setConnecting(false);
        setSourceMessage('Could not reach ' + base + ' (' + reason + ').');
        openPopover();
        toast('Live monitor not reachable — staying on preview data');
      } else {
        setSourceMessage('No live monitor at ' + base + ' (' + reason + ') — showing preview data.');
      }
      return false;
    } finally { connecting = false; }
  }

  function stopPolling() {
    if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  }
  function startPolling() {
    stopPolling();
    if (state.mode !== 'live') return;
    pollTimer = setTimeout(pollOnce, 1000);
  }
  async function pollOnce() {
    pollTimer = null;
    if (state.mode !== 'live') return;
    try {
      const snap = await requestJSON(state.live.base + '/api/v1/all', state.live.token, 3500);
      if (!snap || !snap.cpu) throw new Error('snapshot missing CPU data');
      state.liveData = U.mapSnapshot(snap);
      state.live.failures = 0;
      state.live.connected = true;
      pollTicks += 1;
      renderPreview();
      if (pollTicks % 5 === 0 && window.AMO_UI && !window.AMO_UI.isEditing()) window.AMO_UI.renderGallery();
      updateModeUI();
    } catch (err) {
      state.live.failures += 1;
      state.live.connected = false;
      if (state.live.failures >= 2 && state.liveData) {
        state.liveData = Object.assign({}, state.liveData, { status: 'OFFLINE' });
        renderPreview();
        if (window.AMO_UI && !window.AMO_UI.isEditing()) window.AMO_UI.renderGallery();
      }
      updateModeUI();
    }
    if (state.mode === 'live') pollTimer = setTimeout(pollOnce, 1000);
  }

  function setMode(mode) {
    if (mode === 'preview') {
      state.mode = 'preview';
      stopPolling();
      updateModeUI();
      refreshAll();
      return;
    }
    if (mode === 'live') {
      if (state.live.connected && state.liveData) {
        state.mode = 'live';
        updateModeUI();
        startPolling();
        refreshAll();
      } else {
        connectLive({ auto: false, base: state.live.base, token: state.live.token });
      }
    }
  }

  function setSourceMessage(text) { if (els.sourceMessage) els.sourceMessage.textContent = text || ''; }
  function setConnecting(on) {
    if (els.connectBtn) { els.connectBtn.disabled = !!on; els.connectBtn.textContent = on ? 'Connecting…' : 'Connect'; }
  }
  function openPopover() {
    els.sourcePopover.hidden = false;
    els.sourceBtn.setAttribute('aria-expanded', 'true');
  }
  function closePopover() {
    els.sourcePopover.hidden = true;
    els.sourceBtn.setAttribute('aria-expanded', 'false');
  }
  function togglePopover() {
    if (els.sourcePopover.hidden) {
      els.apiBaseInput.value = state.live.base || defaultBase();
      els.apiTokenInput.value = state.live.token || '';
      openPopover();
      els.apiBaseInput.focus();
    } else closePopover();
  }

  function updateModeUI() {
    const liveActive = state.mode === 'live';
    const data = currentData();
    els.modeLive.classList.toggle('is-active', liveActive);
    els.modeLive.setAttribute('aria-pressed', String(liveActive));
    els.modePreview.classList.toggle('is-active', !liveActive);
    els.modePreview.setAttribute('aria-pressed', String(!liveActive));
    els.liveModeDot.className = 'mode-dot ' + (liveActive && data.status === 'ONLINE' ? 'is-on' : (state.live.connected ? 'is-ready' : ''));
    els.modeLive.title = state.live.connected ? 'Live data from ' + state.live.base : 'Not connected — click to connect to the local AMO Monitor daemon';
    if (els.connectBtn && !connecting) { els.connectBtn.disabled = false; els.connectBtn.textContent = 'Connect'; }
    document.body.dataset.mode = state.mode;
  }

  function toast(message) {
    if (!els.toast) return;
    els.toast.textContent = message;
    els.toast.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => els.toast.classList.remove('is-visible'), 2400);
  }

  // ---------------------------------------------------------------------
  // Wiring
  // ---------------------------------------------------------------------
  function bindPreviewEvents() {
    els.applyPreview.addEventListener('click', applyCurrentPreview);
    els.cancelPreview.addEventListener('click', cancelPreview);
    els.resetBtn.addEventListener('click', resetSaved);
    els.customNameInput.addEventListener('input', onNameInput);
    els.customNameInput.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter') { ev.preventDefault(); els.customNameInput.blur(); }
    });
    els.modePreview.addEventListener('click', () => setMode('preview'));
    els.modeLive.addEventListener('click', () => setMode('live'));
    els.sourceBtn.addEventListener('click', (ev) => { ev.stopPropagation(); togglePopover(); });
    els.closeSource.addEventListener('click', closePopover);
    els.sourceForm.addEventListener('submit', (ev) => {
      ev.preventDefault();
      connectLive({ auto: false, base: els.apiBaseInput.value, token: els.apiTokenInput.value });
    });
    document.addEventListener('click', (ev) => {
      if (els.sourcePopover.hidden) return;
      if (els.sourcePopover.contains(ev.target) || els.sourceBtn.contains(ev.target)) return;
      closePopover();
    });
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && !els.sourcePopover.hidden) { closePopover(); els.sourceBtn.focus(); }
    });
  }

  function init() {
    cacheEls();
    loadState();
    state.data = U.mapSnapshot(U.demoSnapshot());
    bindPreviewEvents();
    renderPreview();
    if (window.AMO_UI && typeof window.AMO_UI.init === 'function') window.AMO_UI.init();
    updateModeUI();
    // Auto-detect a daemon when served from http(s); silently fall back to preview.
    connectLive({ auto: true, base: state.live.base, token: state.live.token });
  }

  window.AMO_APP = {
    state, els, init, resolveView, activeEntry, customNameOf, displayName, paletteForEntry, themeOf, entryThemeId,
    renderWidgetHTML, currentData, renderPreview, refreshAll, previewEntry, applyEntry, applyCurrentPreview,
    cancelPreview, renameEntry, resetSaved, setMode, connectLive, updateModeUI, toast, scrollToPreview, closePopover,
    isEditing: function () {
      const a = document.activeElement;
      return a === els.customNameInput || a === els.apiBaseInput || a === els.apiTokenInput;
    },
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
