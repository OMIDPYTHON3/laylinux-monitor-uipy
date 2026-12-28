/* AMO Monitor — C. Layout Lab, 36 distinct layouts. */
(function () {
  'use strict';
  function L(id, name, description, render, extra) {
    return Object.assign({
      id, name, description, render,
      family: 'layout-lab', familyLabel: 'Layout Lab', kind: 'layout',
    }, extra || {});
  }
  window.AMO_LAYOUT_LAB = [
    L('hero-split', 'Hero Split', 'Two large central readouts', 'hero-split'),
    L('inline-rail', 'Inline Rail', 'Horizontal row with separators', 'inline-rail', { inline: true }),
    L('vertical-compact', 'Vertical Compact', 'Two compact rows', 'vertical-compact'),
    L('soft-cards', 'Soft Cards', 'Soft elevated cards', 'soft-cards'),
    L('dual-gauges', 'Dual Gauges', 'Dual circular gauges', 'dual-gauges'),
    L('accent-rails', 'Accent Rails', 'Colored accent rails', 'accent-rails'),
    L('big-number', 'Big Number', 'Focus on the primary value', 'big-number'),
    L('iconless-tiles', 'Iconless Tiles', 'Compact metric tiles', 'iconless-tiles'),
    L('right-readout', 'Right Readout', 'Value on the right, details on the left', 'right-readout'),
    L('split-columns', 'Split Columns', 'Simple two-column layout', 'split-columns'),
    L('load-bars', 'Load Bars', 'Prominent utilization bars', 'load-bars'),
    L('stacked-rows', 'Stacked Rows', 'CPU and GPU in separate rows', 'stacked-rows'),
    L('ticker-strip-lab', 'Ticker Strip', 'Continuous information ticker', 'ticker-strip-lab', { inline: true }),
    L('glass-panels', 'Glass Panels', 'Layered panels', 'glass-panels'),
    L('activity-lines', 'Activity Lines', 'Activity line beneath each component', 'activity-lines'),
    L('oversized', 'Oversized', 'Larger utilization values', 'oversized'),
    L('terminal-view', 'Terminal View', 'Terminal-inspired view', 'terminal-view'),
    L('four-stats', 'Four Stats', 'Four compact metrics', 'four-stats'),
    L('top-accent', 'Top Accent', 'Cards with colored top edges', 'top-accent'),
    L('side-metrics', 'Side Metrics', 'Value beside hardware details', 'side-metrics'),
    L('split-number', 'Split Number', 'Separated value and description', 'split-number'),
    L('mini-blocks', 'Mini Blocks', 'Small metric blocks', 'mini-blocks'),
    L('horizontal-rows', 'Horizontal Rows', 'One full-width row per component', 'horizontal-rows'),
    L('ring-focus', 'Ring Focus', 'Large circular gauges', 'ring-focus'),
    L('memory-first', 'Memory First', 'RAM and SWAP first', 'memory-first'),
    L('double-cards', 'Double Cards', 'Paired cards', 'double-cards'),
    L('centered', 'Centered', 'Centered and symmetrical', 'centered'),
    L('grid-data', 'Grid Data', 'Metric grid', 'grid-data'),
    L('offset', 'Offset', 'Asymmetrical layout', 'offset'),
    L('outline-pills', 'Outline Pills', 'Thin rounded outlines', 'outline-pills'),
    L('bold-contrast', 'Bold Contrast', 'High contrast and bold values', 'bold-contrast'),
    L('corner-detail', 'Corner Detail', 'Decorative corner details', 'corner-detail'),
    L('reverse-stack', 'Reverse Stack', 'Reversed information order', 'reverse-stack'),
    L('flat-lines', 'Flat Lines', 'Flat rows without cards', 'flat-lines'),
    L('micro-panel', 'Micro Panel', 'Ultra-compact panel', 'micro-panel', { narrow: true }),
    L('sharp-blocks', 'Sharp Blocks', 'Sharp-edged blocks', 'sharp-blocks'),
  ];
})();
