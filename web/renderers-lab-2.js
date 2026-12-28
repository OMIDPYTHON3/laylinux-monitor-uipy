/* AMO Monitor — Layout Lab, part 2 (Right Readout → Activity Lines). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, paletteStyle, bar, levelLine } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val) {
    return '<span class="aw-spec"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }
  function specs4(g) { return spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage); }
  const model = (g, cls) => '<span class="' + (cls || '') + '" title="' + esc(g.model) + '">' + esc(g.model) + '</span>';

  // C. Right Readout — value on the right, details on the left
  reg('right-readout', function (entry, p, d, ctx) {
    const row = (color, left, right, cls) => '<div class="rr-row ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="rr-left">' + left + '</div><div class="rr-right">' + right + '</div></div>';
    const title = (label, modelText, small) => '<div class="rr-title"><span class="rr-tag">' + esc(label) + '</span>' + (modelText ? modelText : '') + (small ? '<em>' + esc(small) + '</em>' : '') + '</div>';
    return shell('rr', 'right-readout', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="rr-list">'
      + row('cpu', title('CPU', model(d.cpu, 'rr-model')) + '<div class="rr-specs">' + specs4(d.cpu) + '</div>' + bar(d.cpu.usagePct, '--w-cpu', 'rr-bar'), V(d.cpu.usageText, 'rr-big') + '<small>utilization</small>')
      + row('gpu', title('GPU', model(d.gpu, 'rr-model')) + '<div class="rr-specs">' + specs4(d.gpu) + '</div>' + bar(d.gpu.usagePct, '--w-gpu', 'rr-bar'), V(d.gpu.usageText, 'rr-big') + '<small>utilization</small>')
      + row('ram', title('RAM', null, d.ram.usedTotal + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : '')) + bar(d.ram.pctValue, '--w-ram', 'rr-bar'), V(d.ram.pctText, 'rr-big') + '<small>in use</small>')
      + row('swap', title('SWAP', null, d.swap.usedTotal) + bar(d.swap.pctValue, '--w-swap', 'rr-bar'), V(d.swap.pctText, 'rr-big') + '<small>in use</small>')
      + row('net', title('NETWORK', null, 'Upload ↑ · Download ↓') + V('↑' + d.net.up, 'rr-mid') + V('↓' + d.net.down, 'rr-mid'), '<small>rate</small>', 'rr-row-net')
      + row('disk', title('DISK', model(d.disk, 'rr-model')) + '<div class="rr-specs">' + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div>' + bar(d.disk.activePct, '--w-disk', 'rr-bar'), V(d.disk.active, 'rr-big') + '<small>active</small>')
      + row('power', title('CPU POWER LIMITS', null, 'Long / short term') + '<div class="rr-specs">' + spec('PL1', d.power.pl1) + spec('PL2', d.power.pl2) + '</div>', V('PL1 ' + d.power.pl1, 'rr-mid') + V('PL2 ' + d.power.pl2, 'rr-mid'), 'rr-row-power')
      + '</div>');
  });

  // C. Split Columns — simple two-column layout
  reg('split-columns', function (entry, p, d, ctx) {
    const proc = (kind, g) => '<section class="sp-proc sp-' + kind + '"><div class="sp-proc-h"><span class="sp-tag" style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>' + model(g, 'sp-model') + V(g.usageText, 'sp-pct') + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'sp-bar') + '<div class="sp-specs">' + specs4(g) + '</div></section>';
    const line = (label, val, sub, color) => '<div class="sp-line"><div><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + (sub ? '<em>' + esc(sub) + '</em>' : '') + '</div>' + V(val, 'sp-line-v') + '</div>';
    return shell('sp', 'split-columns', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="sp-grid">'
      + '<div class="sp-col"><h3>PROCESSING</h3>' + proc('cpu', d.cpu)
      + '<div class="sp-group"><h3>MEMORY</h3>' + line('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram') + line('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap') + '</div>'
      + '<div class="sp-group"><h3>NETWORK</h3>' + line('Upload', '↑' + d.net.up, 'Current rate', 'net') + line('Download', '↓' + d.net.down, 'Current rate', 'net') + '</div></div>'
      + '<div class="sp-col"><h3>GRAPHICS</h3>' + proc('gpu', d.gpu)
      + '<div class="sp-group"><h3>STORAGE</h3>' + line('Disk', d.disk.model, 'Model', 'disk') + line('Active time', d.disk.active, 'Read ' + d.disk.read + ' · Write ' + d.disk.write, 'disk') + '</div>'
      + '<div class="sp-group"><h3>POWER LIMITS</h3>' + line('PL1', d.power.pl1, 'Long term', 'power') + line('PL2', d.power.pl2, 'Short term', 'power') + '</div></div>'
      + '</div>');
  });

  // C. Load Bars — prominent utilization bars
  reg('load-bars', function (entry, p, d, ctx) {
    const row = (label, color, pct, pctText, metaHtml, subHtml) => '<div class="lb-row" style="--rc:var(--w-' + color + ')">'
      + '<div class="lb-h"><span class="lb-k">' + esc(label) + '</span>' + (metaHtml || '') + V(pctText, 'lb-pct') + '</div>'
      + '<div class="lb-track">' + bar(pct, '--w-' + color) + '</div>' + (subHtml ? '<div class="lb-sub">' + subHtml + '</div>' : '') + '</div>';
    return shell('lb', 'load-bars', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="lb-grid"><div class="lb-bars">'
      + row('CPU', 'cpu', d.cpu.usagePct, d.cpu.usageText, model(d.cpu, 'lb-model'), specs4(d.cpu))
      + row('GPU', 'gpu', d.gpu.usagePct, d.gpu.usageText, model(d.gpu, 'lb-model'), specs4(d.gpu))
      + row('RAM', 'ram', d.ram.pctValue, d.ram.pctText, '<span class="lb-meta">' + esc(d.ram.usedTotal + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : '')) + '</span>', '')
      + row('SWAP', 'swap', d.swap.pctValue, d.swap.pctText, '<span class="lb-meta">' + esc(d.swap.usedTotal) + '</span>', '')
      + row('DISK ACTIVE', 'disk', d.disk.activePct, d.disk.active, model(d.disk, 'lb-model'), spec('Read', d.disk.read) + spec('Write', d.disk.write))
      + '</div><div class="lb-side">'
      + '<div class="lb-side-card lb-net"><span class="lb-k" style="color:var(--w-net)">NETWORK</span><div class="lb-net-v">' + V('↑' + d.net.up, 'lb-side-v') + V('↓' + d.net.down, 'lb-side-v') + '</div><em>Upload / Download</em></div>'
      + '<div class="lb-side-card lb-pwr"><span class="lb-k" style="color:var(--w-power)">POWER LIMITS</span><div class="lb-pwr-row"><span>PL1</span>' + bar(Number(d.power.pl1Num) / Math.max(Number(d.power.pl2Num) || 0, 1) * 100 || 0, '--w-power') + V(d.power.pl1, 'lb-pwr-v') + '</div>'
      + '<div class="lb-pwr-row"><span>PL2</span>' + bar(100, '--w-power') + V(d.power.pl2, 'lb-pwr-v') + '</div><em>Long / Short term</em></div>'
      + '</div></div>');
  });

  // C. Stacked Rows — CPU and GPU in separate rows
  reg('stacked-rows', function (entry, p, d, ctx) {
    const row = (num, kind, g) => '<section class="st-row st-' + kind + '" style="--rc:var(--w-' + kind + ')">'
      + '<span class="st-num">' + num + '</span><div class="st-id"><span class="st-tag">' + kind.toUpperCase() + '</span>' + model(g, 'st-model') + '</div>'
      + '<div class="st-mid"><div class="st-specs">' + specs4(g) + '</div><div class="st-track">' + bar(g.usagePct, '--w-' + kind) + '</div></div>'
      + V(g.usageText, 'st-pct') + '</section>';
    const cell = (label, main, sub, color) => '<div class="st-cell" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(main, 'st-cell-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('st', 'stacked-rows', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="st-stack">' + row('01', 'cpu', d.cpu) + row('02', 'gpu', d.gpu) + '</div>'
      + '<div class="st-foot">'
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + cell('DISK · ' + d.disk.modelShort, 'Active ' + d.disk.active, 'Read ' + d.disk.read + ' · Write ' + d.disk.write, 'disk')
      + cell('POWER LIMITS', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '</div>');
  });

  // C. Glass Panels — layered panels
  reg('glass-panels', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="gp-panel gp-hero gp-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="gp-hero-h"><span class="gp-tag">' + kind.toUpperCase() + '</span>' + V(g.usageText, 'gp-pct') + '</div>'
      + model(g, 'gp-model') + bar(g.usagePct, '--w-' + kind, 'gp-bar') + '<div class="gp-specs">' + specs4(g) + '</div></section>';
    const small = (label, main, sub, color, cls) => '<section class="gp-panel gp-small ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span class="gp-k">' + esc(label) + '</span>' + V(main, 'gp-v') + '<em>' + esc(sub) + '</em></section>';
    return shell('gp', 'glass-panels', p,
      '<div class="gp-orb gp-orb-a"></div><div class="gp-orb gp-orb-b"></div>'
      + '<div class="gp-inner">' + head(d, ctx, { cls: 'gp-head', right: meta(d) })
      + '<div class="gp-grid">' + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + small('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + small('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + small('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + '<section class="gp-panel gp-disk" style="--rc:var(--w-disk)"><div class="gp-disk-h"><span class="gp-k" style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'gp-model') + '</div><div class="gp-disk-v">' + V('Active ' + d.disk.active, 'gp-v') + V('Read ' + d.disk.read, 'gp-v') + V('Write ' + d.disk.write, 'gp-v') + '</div>' + bar(d.disk.activePct, '--w-disk', 'gp-bar') + '</section>'
      + '<section class="gp-panel gp-power" style="--rc:var(--w-power)"><span class="gp-k" style="color:var(--w-power)">CPU POWER LIMITS</span><div class="gp-power-v">' + V('PL1 ' + d.power.pl1, 'gp-v') + V('PL2 ' + d.power.pl2, 'gp-v') + '</div><em>Long / short term</em></section>'
      + '</div></div>');
  });

  // C. Vertical Compact — two compact rows
  reg('vertical-compact', function (entry, p, d, ctx) {
    const proc = (kind, g) => '<div class="vc-cell vc-proc vc-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="vc-h"><span class="vc-tag">' + kind.toUpperCase() + '</span>' + model(g, 'vc-model') + V(g.usageText, 'vc-pct') + '</div>'
      + '<div class="vc-specs">' + specs4(g) + '</div></div>';
    const cell = (label, color, main, sub) => '<div class="vc-cell vc-small" style="--rc:var(--w-' + color + ')"><span class="vc-tag">' + esc(label) + '</span>' + V(main, 'vc-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('vc', 'vertical-compact', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="vc-stack"><div class="vc-row vc-row-proc">' + proc('cpu', d.cpu) + proc('gpu', d.gpu) + '</div>'
      + '<div class="vc-row vc-row-small">'
      + cell('RAM', 'ram', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''))
      + cell('SWAP', 'swap', d.swap.usedTotal, d.swap.pctText)
      + cell('NETWORK', 'net', '↑' + d.net.up, '↓' + d.net.down)
      + cell('DISK', 'disk', d.disk.modelShort, 'Active ' + d.disk.active + ' · R ' + d.disk.read + ' · W ' + d.disk.write)
      + cell('POWER', 'power', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2)
      + '</div></div>');
  });

  // C. Activity Lines — activity line beneath each component
  reg('activity-lines', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="al-panel al-hero al-' + kind + '" style="--color:var(--w-' + kind + ')">'
      + '<div class="al-h"><span class="al-tag">' + kind.toUpperCase() + '</span>' + model(g, 'al-model') + V(g.usageText, 'al-pct') + '</div>'
      + '<div class="al-specs">' + specs4(g) + '</div>' + levelLine(g.usagePct, '--w-' + kind) + '</section>';
    const netMax = Math.max(Number(d.net.upNum) || 0, Number(d.net.downNum) || 0, 1);
    return shell('al', 'activity-lines', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="al-grid">' + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + '<section class="al-panel al-small al-ram" style="--color:var(--w-ram)"><div class="al-h"><span class="al-tag">RAM</span>' + V(d.ram.pctText, 'al-pct-s') + '</div><b>' + esc(d.ram.usedTotal) + '</b><em>' + esc(d.ram.typeFreq || '—') + '</em>' + levelLine(d.ram.pctValue, '--w-ram') + '</section>'
      + '<section class="al-panel al-small al-swap" style="--color:var(--w-swap)"><div class="al-h"><span class="al-tag">SWAP</span>' + V(d.swap.pctText, 'al-pct-s') + '</div><b>' + esc(d.swap.usedTotal) + '</b><em>Virtual memory</em>' + levelLine(d.swap.pctValue, '--w-swap') + '</section>'
      + '<section class="al-panel al-small al-disk" style="--color:var(--w-disk)"><div class="al-h"><span class="al-tag">DISK</span>' + V(d.disk.active, 'al-pct-s') + '</div><b title="' + esc(d.disk.model) + '">' + esc(d.disk.modelShort) + '</b><em>R ' + esc(d.disk.read) + ' · W ' + esc(d.disk.write) + '</em>' + levelLine(d.disk.activePct, '--w-disk') + '</section>'
      + '<section class="al-panel al-small al-net" style="--color:var(--w-net)"><div class="al-h"><span class="al-tag">NETWORK</span></div><b>' + esc('↑' + d.net.up + ' · ↓' + d.net.down) + '</b><em>Upload / Download</em>' + levelLine(Number(d.net.downNum) / netMax * 100, '--w-net') + '</section>'
      + '<section class="al-panel al-power" style="--color:var(--w-power)"><div class="al-h"><span class="al-tag">CPU POWER LIMITS</span></div><div class="al-power-v">' + V('PL1 ' + d.power.pl1, 'al-pv') + V('PL2 ' + d.power.pl2, 'al-pv') + '</div><em>Long / short term</em>' + levelLine(d.power.pl1Num / Math.max(Number(d.power.pl2Num) || 1, 1) * 100, '--w-power') + '</section>'
      + '</div>');
  });
})();
