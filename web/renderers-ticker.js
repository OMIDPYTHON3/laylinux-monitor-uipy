/*
 * AMO Monitor — structural renderers for the Ticker Strip family and the
 * one-line historical layouts. Every renderer returns a self-contained HTML
 * string and gets its palette through CSS custom properties.
 */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const esc = U.esc, V = U.V, status = U.status, nameTag = U.nameTag, paletteStyle = U.paletteStyle, lineGroups = U.lineGroups;

  function statusGroup(d, ctx, cls) {
    return '<span class="lg-group tk-status-group ' + (cls || '') + '">' + status(d) + nameTag(ctx, 'tk-name') + '</span>';
  }
  function joined(groups, sepClass) {
    return groups.map((g, i) => (i ? '<span class="' + sepClass + '" aria-hidden="true"></span>' : '') + '<span class="lg-group" data-k="' + g.k + '">' + g.html + '</span>').join('');
  }

  // ---------------------------------------------------------------------
  // Ticker Strip Lab (21 style variants, all one horizontal data line)
  // ---------------------------------------------------------------------
  reg('ticker', function (entry, p, d, ctx) {
    const v = (entry.options && entry.options.variant) || 'classic';
    const groups = lineGroups(d, { shortLabels: v === 'ultra-compact' });
    const withHeader = v === 'compact-status';
    const body = (withHeader ? '' : statusGroup(d, ctx)) + (withHeader ? '' : '<span class="tk-sep" aria-hidden="true"></span>') + joined(groups, 'tk-sep');
    return '<div class="aw tk tk--' + v + '" data-render="ticker" data-variant="' + v + '" data-flow="inline" style="' + paletteStyle(p) + '">'
      + (withHeader ? '<div class="tk-head"><div class="tk-head-l">' + status(d) + nameTag(ctx, 'tk-name') + '</div><span class="tk-time">' + esc(d.updatedLabel) + '</span></div>' : '')
      + '<div class="tk-line">' + body + '</div>'
      + '</div>';
  });

  // ---------------------------------------------------------------------
  // B. One-Line — all information in one line
  // ---------------------------------------------------------------------
  reg('one-line', function (entry, p, d, ctx) {
    const groups = lineGroups(d, { shortLabels: false });
    return '<div class="aw ol" data-render="one-line" data-flow="inline" style="' + paletteStyle(p) + '">'
      + '<div class="ol-row">' + statusGroup(d, ctx) + '<span class="ol-sep" aria-hidden="true">/</span>'
      + groups.map((g) => '<span class="lg-group" data-k="' + g.k + '">' + g.html + '</span>').join('<span class="ol-sep" aria-hidden="true">/</span>')
      + '</div></div>';
  });

  // ---------------------------------------------------------------------
  // B. Ultra Compact — minimum height
  // ---------------------------------------------------------------------
  reg('ultra-compact', function (entry, p, d, ctx) {
    const groups = lineGroups(d, { shortLabels: true });
    return '<div class="aw uc" data-render="ultra-compact" data-flow="inline" style="' + paletteStyle(p) + '">'
      + '<div class="uc-row">' + statusGroup(d, ctx) + '<span class="uc-sep" aria-hidden="true"></span>'
      + groups.map((g) => '<span class="lg-group" data-k="' + g.k + '">' + g.html + '</span>').join('<span class="uc-sep" aria-hidden="true"></span>')
      + '</div></div>';
  });

  // ---------------------------------------------------------------------
  // C. Inline Rail — horizontal row with separators
  // ---------------------------------------------------------------------
  reg('inline-rail', function (entry, p, d, ctx) {
    const groups = lineGroups(d, { shortLabels: false });
    return '<div class="aw ir" data-render="inline-rail" data-flow="inline" style="' + paletteStyle(p) + '">'
      + '<div class="ir-rail"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>'
      + '<div class="ir-row">' + statusGroup(d, ctx) + '<span class="ir-sep" aria-hidden="true"></span>'
      + groups.map((g) => '<span class="lg-group" data-k="' + g.k + '">' + g.html + '</span>').join('<span class="ir-sep" aria-hidden="true"></span>')
      + '</div></div>';
  });

  // ---------------------------------------------------------------------
  // C. Ticker Strip (Layout Lab historical reference) — continuous ticker
  // ---------------------------------------------------------------------
  reg('ticker-strip-lab', function (entry, p, d, ctx) {
    const groups = lineGroups(d, { shortLabels: false });
    return '<div class="aw tsl" data-render="ticker-strip-lab" data-flow="inline" style="' + paletteStyle(p) + '">'
      + '<span class="tsl-lead">' + status(d) + nameTag(ctx, 'tsl-name') + '</span>'
      + '<span class="tsl-diamond" aria-hidden="true"></span>'
      + groups.map((g, i) => (i ? '<span class="tsl-diamond" aria-hidden="true"></span>' : '') + '<span class="lg-group" data-k="' + g.k + '">' + g.html + '</span>').join('')
      + '</div>';
  });
})();
