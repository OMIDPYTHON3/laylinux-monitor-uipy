/* AMO Monitor — D. Ticker Strip Lab, 21 named styles. */
(function () {
  'use strict';
  function T(id, name, description, variant, extra) {
    return Object.assign({
      id, name, description, render: 'ticker', options: { variant },
      family: 'ticker-strip', familyLabel: 'Ticker Strip', kind: 'ticker', inline: true,
    }, extra || {});
  }
  window.AMO_TICKER_STRIP_LAB = [
    T('classic-ticker', 'Classic Ticker', 'Clean separators, balanced spacing', 'classic'),
    T('pure-inline', 'Pure Inline', 'No bars or boxes, spaced values', 'pure'),
    T('wide-spacing', 'Wide Spacing', 'Extra breathing room', 'wide'),
    T('ticker-ultra-compact', 'Ultra Compact', 'Small type, readable density', 'ultra-compact'),
    T('large-readout', 'Large Readout', 'Larger values and labels', 'large'),
    T('soft-capsules', 'Soft Capsules', 'Subtle rounded metric groups', 'capsules'),
    T('underlined-ticker', 'Underlined Ticker', 'Fine accent beneath each metric', 'underlined'),
    T('centered-strip', 'Centered Strip', 'Centered single-line composition', 'centered'),
    T('minimal-flat', 'Minimal Flat', 'No outer card or decoration', 'minimal-flat'),
    T('soft-dark-panel', 'Soft Dark Panel', 'Soft gradient dark surface', 'soft-panel'),
    T('subtle-glow', 'Subtle Glow', 'Low-key colored edge glow', 'glow'),
    T('compact-status', 'Compact Status', 'Short status header', 'compact-status'),
    T('ticker-only', 'Ticker Only', 'Data line without a header', 'only'),
    T('monochrome-dark', 'Monochrome Dark', 'Neutral grayscale palette', 'monochrome', { paletteId: 'ticker-monochrome-dark' }),
    T('deep-cyan', 'Deep Cyan', 'Cool cyan and blue accents', 'deep-cyan', { paletteId: 'ticker-deep-cyan' }),
    T('midnight-purple', 'Midnight Purple', 'Violet hardware accents', 'midnight-purple', { paletteId: 'ticker-midnight-purple' }),
    T('forest-dark', 'Forest Dark', 'Muted green palette', 'forest-dark', { paletteId: 'ticker-forest-dark' }),
    T('amber-night', 'Amber Night', 'Warm amber highlights', 'amber-night', { paletteId: 'ticker-amber-night' }),
    T('rose-graphite', 'Rose Graphite', 'Soft rose and graphite', 'rose-graphite', { paletteId: 'ticker-rose-graphite' }),
    T('nord-night', 'Nord Night', 'Cool Nord-inspired palette', 'nord-night', { paletteId: 'ticker-nord-night' }),
    T('dracula-night', 'Dracula Night', 'Purple and cyan contrast', 'dracula-night', { paletteId: 'ticker-dracula-night' }),
  ];
})();
