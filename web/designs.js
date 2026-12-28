/*
 * AMO Monitor — gallery assembly.
 * Exposes the 107 named entries to the widget studio as `window.AMO`.
 */
(function () {
  'use strict';

  const themes = window.AMO_THEMES || [];
  const specialThemes = window.AMO_SPECIAL_THEMES || [];
  const original = window.AMO_ORIGINAL_LAYOUTS || [];
  const lab = window.AMO_LAYOUT_LAB || [];
  const tickers = window.AMO_TICKER_STRIP_LAB || [];
  const curated = window.AMO_CURATED_PAIRS || [];

  const structural = original.concat(lab, tickers);
  const structuralById = {};
  structural.forEach((entry) => { structuralById[entry.id] = entry; });

  const resolvedCurated = curated.map((pair) => {
    const base = structuralById[pair.baseId];
    return Object.assign({}, pair, {
      render: base.render,
      options: base.options || {},
      inline: !!base.inline,
      narrow: !!base.narrow,
      baseName: base.name,
      baseDescription: base.description,
      baseFamilyLabel: base.familyLabel,
    });
  });

  const entries = themes.concat(original, lab, tickers, resolvedCurated);
  const themesById = {};
  themes.concat(specialThemes).forEach((theme) => { themesById[theme.id] = theme; });
  const entriesById = {};
  entries.forEach((entry) => { entriesById[entry.id] = entry; });

  const families = [
    { id: 'all', label: 'All designs' },
    { id: 'themes', label: 'Themes' },
    { id: 'original', label: 'Original Layouts' },
    { id: 'layout-lab', label: 'Layout Lab' },
    { id: 'ticker-strip', label: 'Ticker Strip' },
    { id: 'curated', label: 'Curated Pairs' },
  ];

  window.AMO = {
    themes,
    specialThemes,
    themesById,
    entries,
    entriesById,
    structural,
    curated: resolvedCurated,
    families,
    sourceCount: themes.length + original.length + lab.length + tickers.length,
    defaults: { entryId: 'classic-ticker', themeId: 'graphite' },
  };
})();
