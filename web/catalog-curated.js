/*
 * AMO Monitor — Curated Pairs.
 *
 * The brief asks for 107 gallery entries while its four source lists name
 * 87 styles (20 + 10 + 36 + 21). Every one of those 87 is kept untouched;
 * these 20 named palette × layout pairings complete the 107-entry gallery.
 */
(function () {
  'use strict';
  function C(id, name, baseId, themeId) {
    return {
      id, name, baseId, themeId,
      family: 'curated', familyLabel: 'Curated Pairs', kind: 'curated',
      description: 'A curated pairing of ' + baseId.split('-').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')
        + ' with ' + themeId.split('-').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' '),
    };
  }
  window.AMO_CURATED_PAIRS = [
    C('pair-obsidian-classic', 'Obsidian Classic', 'classic-ticker', 'obsidian'),
    C('pair-midnight-pure', 'Midnight Pure', 'pure-inline', 'midnight-blue'),
    C('pair-nord-card-split', 'Nord Card Split', 'card-split', 'nord'),
    C('pair-dracula-big-readout', 'Dracula Big Readout', 'big-readout', 'dracula'),
    C('pair-matrix-terminal', 'Matrix Terminal', 'terminal', 'matrix'),
    C('pair-amber-meter-focus', 'Amber Meter Focus', 'meter-focus', 'amber'),
    C('pair-crimson-side-rail', 'Crimson Side Rail', 'side-rail', 'crimson'),
    C('pair-ocean-horizontal', 'Ocean Horizontal', 'horizontal', 'ocean'),
    C('pair-violet-dual-gauges', 'Violet Dual Gauges', 'dual-gauges', 'violet'),
    C('pair-cyber-ring-focus', 'Cyber Ring Focus', 'ring-focus', 'cyber'),
    C('pair-forest-stacked-rows', 'Forest Stacked Rows', 'stacked-rows', 'forest'),
    C('pair-ice-glass-panels', 'Ice Glass Panels', 'glass-panels', 'ice'),
    C('pair-rose-gold-soft-cards', 'Rose Gold Soft Cards', 'soft-cards', 'rose-gold'),
    C('pair-paper-bold-contrast', 'Paper Dark Bold Contrast', 'bold-contrast', 'paper-dark'),
    C('pair-slate-split-columns', 'Slate Split Columns', 'split-columns', 'slate'),
    C('pair-solarized-flat-lines', 'Solarized Flat Lines', 'flat-lines', 'solarized'),
    C('pair-catppuccin-soft-capsules', 'Catppuccin Soft Capsules', 'soft-capsules', 'catppuccin'),
    C('pair-mono-micro-panel', 'Minimal Mono Micro Panel', 'micro-panel', 'minimal-mono'),
    C('pair-compact-neon-ultra', 'Compact Neon Ultra Compact', 'ticker-ultra-compact', 'compact-neon'),
    C('pair-ocean-ticker-only', 'Ocean Ticker Only', 'ticker-only', 'ocean'),
  ];
})();
