/* AMO Monitor — B. Original 10 layout variations. */
(function () {
  'use strict';
  function L(id, name, description, render, extra) {
    return Object.assign({
      id, name, description, render,
      family: 'original', familyLabel: 'Original Layouts', kind: 'layout',
    }, extra || {});
  }
  window.AMO_ORIGINAL_LAYOUTS = [
    L('one-line', 'One-Line', 'All information in one line', 'one-line', { inline: true }),
    L('ultra-compact', 'Ultra Compact', 'Minimum height', 'ultra-compact', { inline: true }),
    L('big-readout', 'Big Readout', 'Large, readable values', 'big-readout'),
    L('horizontal', 'Horizontal', 'CPU and GPU side by side', 'horizontal'),
    L('vertical-stack', 'Vertical Stack', 'CPU and GPU stacked', 'vertical-stack'),
    L('card-split', 'Card Split', 'Separate cards', 'card-split'),
    L('terminal', 'Terminal', 'Terminal-inspired appearance', 'terminal'),
    L('side-rail', 'Side Rail', 'Main information plus side rail', 'side-rail'),
    L('meter-focus', 'Meter Focus', 'Emphasis on utilization meters', 'meter-focus'),
    L('flat-minimal', 'Flat Minimal', 'No frame or decoration', 'flat-minimal'),
  ];
})();
