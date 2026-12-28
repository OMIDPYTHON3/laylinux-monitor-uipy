/* AMO Monitor — Layout Lab, part 5 (Outline Pills → Sharp Blocks). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, status, nameTag, paletteStyle, bar } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val) {
    return '<span class="aw-spec"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }
  function specs4(g) { return spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage); }
  const model = (g, cls) => '<span class="' + (cls || '') + '" title="' + esc(g.model) + '">' + esc(g.model) + '</span>';

  // C. Outline Pills — thin rounded outlines
  reg('outline-pills', function (entry, p, d, ctx) {
    const proc = (kind, g) => '<div class="op-pill op-proc op-' + kind + '" style="--rc:var(--w-' + kind + ')"><span class="op-tag">' + kind.toUpperCase() + '</span>' + model(g, 'op-model') + V(g.usageText, 'op-strong') + V(g.clock) + V(g.temp) + V(g.power) + V(g.voltage) + '</div>';
    const pill = (label, color, body, cls) => '<div class="op-pill ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span class="op-tag">' + esc(label) + '</span>' + body + '</div>';
    return shell('op', 'outline-pills', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="op-wrap">'
      + '<div class="op-row">' + proc('cpu', d.cpu) + proc('gpu', d.gpu) + '</div>'
      + '<div class="op-row">'
      + pill('RAM', 'ram', V(d.ram.usedTotal, 'op-strong') + V(d.ram.pctText) + (d.ram.typeFreq ? '<span class="op-model">' + esc(d.ram.typeFreq) + '</span>' : ''))
      + pill('SWAP', 'swap', V(d.swap.usedTotal, 'op-strong') + V(d.swap.pctText))
      + pill('NETWORK', 'net', V('↑' + d.net.up, 'op-strong') + V('↓' + d.net.down, 'op-strong'))
      + pill('POWER', 'power', '<span class="op-m"><i>PL1</i>' + V(d.power.pl1) + '</span><span class="op-m"><i>PL2</i>' + V(d.power.pl2) + '</span>')
      + '</div>'
      + '<div class="op-row">'
      + pill('DISK', 'disk', model(d.disk, 'op-model') + '<span class="op-m"><i>Active</i>' + V(d.disk.active, 'op-strong') + '</span><span class="op-m"><i>Read</i>' + V(d.disk.read) + '</span><span class="op-m"><i>Write</i>' + V(d.disk.write) + '</span>', 'op-disk')
      + '</div></div>');
  });

  // C. Bold Contrast — high contrast and bold values
  reg('bold-contrast', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="bc-hero bc-' + kind + '"><div class="bc-hero-h"><span>' + kind.toUpperCase() + '</span>' + model(g, 'bc-model') + '</div>'
      + '<div class="bc-pct">' + V(g.usageText, 'bc-big') + '</div><div class="bc-specs">' + specs4(g) + '</div></section>';
    const cell = (label, main, sub, color) => '<div class="bc-cell" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(main, 'bc-cell-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('bc', 'bold-contrast', p,
      '<div class="bc-head">' + status(d) + nameTag(ctx, 'bc-name') + '<span class="aw-time">' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="bc-heroes">' + hero('cpu', d.cpu) + hero('gpu', d.gpu) + '</div>'
      + '<div class="bc-foot">'
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + cell('DISK · ' + d.disk.modelShort, 'Active ' + d.disk.active, 'R ' + d.disk.read + ' · W ' + d.disk.write, 'disk')
      + cell('POWER', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '</div>');
  });

  // C. Corner Detail — decorative corner details
  reg('corner-detail', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="cd-hero cd-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="cd-hero-h"><span>' + kind.toUpperCase() + '</span>' + model(g, 'cd-model') + '</div>'
      + V(g.usageText, 'cd-pct') + bar(g.usagePct, '--w-' + kind, 'cd-bar') + '<div class="cd-specs">' + specs4(g) + '</div></section>';
    const cell = (label, main, sub, color) => '<div class="cd-cell" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(main, 'cd-cell-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('cd', 'corner-detail', p,
      '<i class="cd-corner cd-tl"></i><i class="cd-corner cd-tr"></i><i class="cd-corner cd-bl"></i><i class="cd-corner cd-br"></i>'
      + head(d, ctx, { cls: 'cd-head', right: meta(d) })
      + '<div class="cd-main">' + hero('cpu', d.cpu) + hero('gpu', d.gpu) + '</div>'
      + '<div class="cd-foot">'
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up + ' ↓' + d.net.down, 'Up / Down', 'net')
      + cell('DISK', d.disk.modelShort, 'Active ' + d.disk.active + ' · R ' + d.disk.read + ' · W ' + d.disk.write, 'disk')
      + cell('POWER', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '</div>');
  });

  // C. Reverse Stack — reversed information order
  reg('reverse-stack', function (entry, p, d, ctx) {
    const proc = (kind, g) => '<section class="rv-row rv-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="rv-id"><span class="rv-tag">' + kind.toUpperCase() + '</span>' + model(g, 'rv-model') + '</div>'
      + '<div class="rv-specs">' + specs4(g) + '</div><div class="rv-meter">' + bar(g.usagePct, '--w-' + kind) + '</div>' + V(g.usageText, 'rv-pct') + '</section>';
    const cell = (label, main, sub, color) => '<div class="rv-cell" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(main, 'rv-cell-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('rv', 'reverse-stack', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="rv-stack">'
      + '<section class="rv-disk" style="--rc:var(--w-disk)"><div class="rv-id"><span class="rv-tag">DISK</span>' + model(d.disk, 'rv-model') + '</div><div class="rv-specs">' + spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div><div class="rv-meter">' + bar(d.disk.activePct, '--w-disk') + '</div>' + V(d.disk.active, 'rv-pct') + '</section>'
      + '<div class="rv-cells">'
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + cell('POWER LIMITS', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '</div>'
      + proc('gpu', d.gpu) + proc('cpu', d.cpu)
      + '</div>');
  });

  // C. Flat Lines — flat rows without cards
  reg('flat-lines', function (entry, p, d, ctx) {
    const row = (color, idHtml, metrics, cls) => '<div class="fl-row ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="fl-id">' + idHtml + '</div><div class="fl-metrics">' + metrics + '</div></div>';
    const id = (label, sub) => '<span class="fl-tag">' + esc(label) + '</span>' + (sub ? model(sub, 'fl-model') : '');
    return shell('fl', 'flat-lines', p,
      head(d, ctx, { cls: 'fl-head', right: meta(d) })
      + '<div class="fl-list">'
      + row('cpu', id('CPU', d.cpu), V(d.cpu.usageText, 'fl-strong') + V(d.cpu.clock) + V(d.cpu.temp) + V(d.cpu.power) + V(d.cpu.voltage))
      + row('gpu', id('GPU', d.gpu), V(d.gpu.usageText, 'fl-strong') + V(d.gpu.clock) + V(d.gpu.temp) + V(d.gpu.power) + V(d.gpu.voltage))
      + row('ram', id('RAM', null), V(d.ram.usedTotal, 'fl-strong') + V(d.ram.pctText) + (d.ram.typeFreq ? '<span class="fl-type">' + esc(d.ram.typeFreq) + '</span>' : ''))
      + row('swap', id('SWAP', null), V(d.swap.usedTotal, 'fl-strong') + V(d.swap.pctText))
      + row('net', id('NETWORK', null), V('↑' + d.net.up, 'fl-strong') + V('↓' + d.net.down, 'fl-strong') + '<span class="fl-type">Upload / Download</span>')
      + row('disk', '<span class="fl-tag">DISK</span>' + model(d.disk, 'fl-model'), '<span class="fl-pair"><i>Active</i>' + V(d.disk.active, 'fl-strong') + '</span><span class="fl-pair"><i>Read</i>' + V(d.disk.read) + '</span><span class="fl-pair"><i>Write</i>' + V(d.disk.write) + '</span>')
      + row('power', '<span class="fl-tag">POWER</span><span class="fl-model">CPU limits</span>', '<span class="fl-pair"><i>PL1</i>' + V(d.power.pl1, 'fl-strong') + '</span><span class="fl-pair"><i>PL2</i>' + V(d.power.pl2, 'fl-strong') + '</span>')
      + '</div>');
  });

  // C. Micro Panel — ultra-compact panel
  reg('micro-panel', function (entry, p, d, ctx) {
    const cell = (label, color, main, specs, cls) => '<div class="mp-cell ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span class="mp-k">' + esc(label) + '</span><b class="mp-main">' + esc(main) + '</b>' + (specs || '') + '</div>';
    return shell('mp', 'micro-panel', p,
      '<div class="mp-head">' + status(d, 'mp-status') + nameTag(ctx, 'mp-name') + '<span class="aw-time">' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="mp-grid">'
      + cell('CPU', 'cpu', d.cpu.usageText, model(d.cpu, 'mp-model') + '<em>' + esc(d.cpu.clock + ' · ' + d.cpu.temp + ' · ' + d.cpu.power + ' · ' + d.cpu.voltage) + '</em>', 'mp-wide')
      + cell('GPU', 'gpu', d.gpu.usageText, model(d.gpu, 'mp-model') + '<em>' + esc(d.gpu.clock + ' · ' + d.gpu.temp + ' · ' + d.gpu.power + ' · ' + d.gpu.voltage) + '</em>', 'mp-wide')
      + cell('RAM', 'ram', d.ram.pctText, '<em>' + esc(d.ram.usedTotal + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : '')) + '</em>')
      + cell('SWAP', 'swap', d.swap.pctText, '<em>' + esc(d.swap.usedTotal) + '</em>')
      + cell('NET', 'net', '↑' + d.net.up, '<em>↓' + esc(d.net.down) + '</em>')
      + cell('LIMITS', 'power', 'PL1 ' + d.power.pl1, '<em>PL2 ' + esc(d.power.pl2) + '</em>')
      + cell('DISK · ' + d.disk.model, 'disk', d.disk.active + ' active', '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em>', 'mp-full')
      + '</div>');
  });

  // C. Sharp Blocks — sharp-edged blocks
  reg('sharp-blocks', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="sb-block sb-hero sb-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="sb-h"><span>' + kind.toUpperCase() + '</span>' + model(g, 'sb-model') + '</div>'
      + '<div class="sb-big">' + V(g.usageText, 'sb-big-v') + '</div><div class="sb-track">' + bar(g.usagePct, '--w-' + kind) + '</div><div class="sb-specs">' + specs4(g) + '</div></section>';
    const block = (label, color, body, cls) => '<section class="sb-block ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="sb-h"><span>' + esc(label) + '</span></div>' + body + '</section>';
    return shell('sb', 'sharp-blocks', p,
      '<div class="sb-top">' + status(d) + nameTag(ctx, 'sb-name') + '<span class="aw-time">' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="sb-grid">'
      + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + block('RAM', 'ram', V(d.ram.usedTotal, 'sb-v') + V(d.ram.pctText, 'sb-v2') + (d.ram.typeFreq ? '<em>' + esc(d.ram.typeFreq) + '</em>' : ''))
      + block('SWAP', 'swap', V(d.swap.usedTotal, 'sb-v') + V(d.swap.pctText, 'sb-v2') + '<em>Virtual memory</em>')
      + block('NETWORK', 'net', '<div class="sb-two">' + V('↑' + d.net.up, 'sb-v') + V('↓' + d.net.down, 'sb-v') + '</div><em>Upload / Download</em>')
      + block('CPU LIMITS', 'power', '<div class="sb-two">' + V('PL1 ' + d.power.pl1, 'sb-v') + V('PL2 ' + d.power.pl2, 'sb-v') + '</div><em>Long / short term</em>')
      + block('DISK · ' + d.disk.model, 'disk', '<div class="sb-disk-row"><span>' + V('Active ' + d.disk.active, 'sb-v') + '</span><span>' + V('Read ' + d.disk.read, 'sb-v') + '</span><span>' + V('Write ' + d.disk.write, 'sb-v') + '</span></div>', 'sb-disk')
      + '</div>');
  });
})();
