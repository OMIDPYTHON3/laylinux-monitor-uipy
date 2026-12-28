/* AMO Monitor — Layout Lab, part 4 (Horizontal Rows → Offset). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, status, nameTag, paletteStyle, bar, ring } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val) {
    return '<span class="aw-spec"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }
  function specs4(g) { return spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage); }
  const model = (g, cls) => '<span class="' + (cls || '') + '" title="' + esc(g.model) + '">' + esc(g.model) + '</span>';
  function segments(pct, count) {
    const n = Math.round(U.clamp(pct) / 100 * count);
    let out = '';
    for (let i = 0; i < count; i++) out += '<i class="' + (i < n ? 'on' : '') + '"></i>';
    return out;
  }

  // C. Horizontal Rows — one full-width row per component
  reg('horizontal-rows', function (entry, p, d, ctx) {
    const procRow = (kind, g) => '<div class="hr-row hr-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="hr-id"><span class="hr-tag">' + kind.toUpperCase() + '</span>' + model(g, 'hr-model') + '</div>'
      + '<div class="hr-specs">' + specs4(g) + '</div><div class="hr-meter">' + bar(g.usagePct, '--w-' + kind) + '</div>' + V(g.usageText, 'hr-val') + '</div>';
    const row = (color, id, specs, meterPct, val, cls) => '<div class="hr-row ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="hr-id">' + id + '</div><div class="hr-specs">' + specs + '</div><div class="hr-meter">' + (meterPct == null ? '' : bar(meterPct, '--w-' + color)) + '</div>' + (val ? V(val, 'hr-val') : '<span class="hr-val hr-val-na">—</span>') + '</div>';
    return shell('hr', 'horizontal-rows', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="hr-list">'
      + procRow('cpu', d.cpu) + procRow('gpu', d.gpu)
      + row('ram', '<span class="hr-tag">RAM</span><span class="hr-model">' + esc(d.ram.usedTotal) + '</span>', (d.ram.typeFreq ? '<span class="hr-note">' + esc(d.ram.typeFreq) + '</span>' : '') + spec('Used', d.ram.usedTotal), d.ram.pctValue, d.ram.pctText)
      + row('swap', '<span class="hr-tag">SWAP</span><span class="hr-model">' + esc(d.swap.usedTotal) + '</span>', '<span class="hr-note">Virtual memory</span>', d.swap.pctValue, d.swap.pctText)
      + row('net', '<span class="hr-tag">NETWORK</span><span class="hr-model">Transfer</span>', spec('Upload', '↑' + d.net.up) + spec('Download', '↓' + d.net.down), null, '', 'hr-row-net')
      + row('disk', '<span class="hr-tag">DISK</span>' + model(d.disk, 'hr-model'), spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write), d.disk.activePct, d.disk.active)
      + row('power', '<span class="hr-tag">POWER</span><span class="hr-model">CPU limits</span>', spec('PL1', d.power.pl1) + spec('PL2', d.power.pl2), null, '', 'hr-row-power')
      + '</div>');
  });

  // C. Ring Focus — large circular gauges
  reg('ring-focus', function (entry, p, d, ctx) {
    const big = (kind, g) => '<div class="rf-big rf-' + kind + '">'
      + ring(g.usagePct, '--w-' + kind, 188, 14, 'rf-ring', '<span class="rf-ring-v">' + V(g.usageText, 'rf-ring-big') + '</span><span class="rf-ring-k">' + kind.toUpperCase() + '</span>')
      + model(g, 'rf-model') + '<div class="rf-specs">' + specs4(g) + '</div></div>';
    const small = (label, pct, val, sub, color) => '<div class="rf-small"><div class="rf-small-ring">' + ring(pct, '--w-' + color, 88, 8, 'rf-ring-sm', V(val, 'rf-ring-sm-v')) + '</div>'
      + '<div class="rf-small-info"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span><em>' + esc(sub) + '</em></div></div>';
    return shell('rf', 'ring-focus', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="rf-main"><div class="rf-bigs">' + big('cpu', d.cpu) + big('gpu', d.gpu) + '</div>'
      + '<div class="rf-side">'
      + small('RAM', d.ram.pctValue, d.ram.pctText, d.ram.usedTotal + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + small('SWAP', d.swap.pctValue, d.swap.pctText, d.swap.usedTotal + ' used', 'swap')
      + small('DISK ACTIVE', d.disk.activePct, d.disk.active, d.disk.modelShort + ' · R ' + d.disk.read + ' · W ' + d.disk.write, 'disk')
      + '</div></div>'
      + '<div class="rf-foot">'
      + '<div class="rf-foot-card" style="--rc:var(--w-net)"><span>NETWORK</span>' + V('↑' + d.net.up, 'rf-foot-v') + V('↓' + d.net.down, 'rf-foot-v') + '<em>Upload / Download</em></div>'
      + '<div class="rf-foot-card" style="--rc:var(--w-power)"><span>CPU POWER LIMITS</span>' + V('PL1 ' + d.power.pl1, 'rf-foot-v') + V('PL2 ' + d.power.pl2, 'rf-foot-v') + '<em>Long / short term</em></div>'
      + '</div>');
  });

  // C. Memory First — RAM and SWAP first
  reg('memory-first', function (entry, p, d, ctx) {
    const memCard = (kind, label, main, pct, pctText, sub, color) => '<section class="mfirst-card mfirst-' + kind + '" style="--rc:var(--w-' + color + ')"><div class="mfirst-h"><div><span class="mfirst-k">' + esc(label) + '</span>' + V(main, 'mfirst-main') + '</div>' + V(pctText, 'mfirst-pct') + '</div>'
      + '<div class="mfirst-seg">' + segments(pct, 16) + '</div><em>' + esc(sub) + '</em></section>';
    const proc = (kind, g) => '<section class="mfirst-proc" style="--rc:var(--w-' + kind + ')"><div class="mfirst-p-h"><span class="mfirst-k">' + kind.toUpperCase() + '</span>' + model(g, 'mfirst-model') + V(g.usageText, 'mfirst-pct2') + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'mfirst-bar') + '<div class="mfirst-specs">' + specs4(g) + '</div></section>';
    return shell('mfirst', 'memory-first', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="mfirst-top">'
      + memCard('ram', 'RAM', d.ram.usedTotal, d.ram.pctValue, d.ram.pctText, d.ram.typeFreq || 'System memory', 'ram')
      + memCard('swap', 'SWAP', d.swap.usedTotal, d.swap.pctValue, d.swap.pctText, 'Virtual memory', 'swap')
      + '</div>'
      + '<div class="mfirst-procs">' + proc('cpu', d.cpu) + proc('gpu', d.gpu) + '</div>'
      + '<div class="mfirst-foot">'
      + '<div class="mfirst-foot-card" style="--rc:var(--w-net)"><span>NETWORK</span><div>' + V('↑' + d.net.up, 'mfirst-fv') + V('↓' + d.net.down, 'mfirst-fv') + '</div><em>Upload / Download</em></div>'
      + '<div class="mfirst-foot-card" style="--rc:var(--w-disk)"><span>DISK · ' + esc(d.disk.modelShort) + '</span><div>' + V(d.disk.active, 'mfirst-fv') + V(d.disk.read, 'mfirst-fv') + V(d.disk.write, 'mfirst-fv') + '</div><em>Active · Read · Write</em></div>'
      + '<div class="mfirst-foot-card" style="--rc:var(--w-power)"><span>CPU POWER LIMITS</span><div>' + V('PL1 ' + d.power.pl1, 'mfirst-fv') + V('PL2 ' + d.power.pl2, 'mfirst-fv') + '</div><em>Long / short term</em></div>'
      + '</div>');
  });

  // C. Double Cards — paired cards
  reg('double-cards', function (entry, p, d, ctx) {
    const pair = (label, color, left, right, cls) => '<section class="dc-card ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="dc-h"><span>' + esc(label) + '</span></div><div class="dc-pair">' + left + right + '</div></section>';
    const proc = (kind, g, left) => '<div class="dc-side ' + (left ? 'dc-left' : 'dc-right') + '"><span class="dc-k" style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>' + model(g, 'dc-model') + V(g.usageText, 'dc-pct') + bar(g.usagePct, '--w-' + kind, 'dc-bar') + '<div class="dc-specs">' + specs4(g) + '</div></div>';
    return shell('dc', 'double-cards', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="dc-grid">'
      + pair('PROCESSORS', 'cpu', '<div class="dc-side dc-left"><span class="dc-k" style="color:var(--w-cpu)">CPU</span>' + model(d.cpu, 'dc-model') + V(d.cpu.usageText, 'dc-pct') + bar(d.cpu.usagePct, '--w-cpu', 'dc-bar') + '<div class="dc-specs">' + specs4(d.cpu) + '</div></div>',
        '<div class="dc-side dc-right"><span class="dc-k" style="color:var(--w-gpu)">GPU</span>' + model(d.gpu, 'dc-model') + V(d.gpu.usageText, 'dc-pct') + bar(d.gpu.usagePct, '--w-gpu', 'dc-bar') + '<div class="dc-specs">' + specs4(d.gpu) + '</div></div>')
      + pair('MEMORY', 'ram', '<div class="dc-side dc-left"><span class="dc-k" style="color:var(--w-ram)">RAM</span>' + V(d.ram.usedTotal, 'dc-main') + V(d.ram.pctText, 'dc-pct') + bar(d.ram.pctValue, '--w-ram', 'dc-bar') + '<em>' + esc(d.ram.typeFreq || '—') + '</em></div>',
        '<div class="dc-side dc-right"><span class="dc-k" style="color:var(--w-swap)">SWAP</span>' + V(d.swap.usedTotal, 'dc-main') + V(d.swap.pctText, 'dc-pct') + bar(d.swap.pctValue, '--w-swap', 'dc-bar') + '<em>Virtual memory</em></div>')
      + pair('NETWORK & LIMITS', 'net', '<div class="dc-side dc-left"><span class="dc-k" style="color:var(--w-net)">NETWORK</span><div class="dc-two">' + V('↑' + d.net.up, 'dc-main') + V('↓' + d.net.down, 'dc-main') + '</div><em>Upload / Download</em></div>',
        '<div class="dc-side dc-right"><span class="dc-k" style="color:var(--w-power)">CPU POWER</span><div class="dc-two">' + V('PL1 ' + d.power.pl1, 'dc-main') + V('PL2 ' + d.power.pl2, 'dc-main') + '</div><em>Long / short term</em></div>')
      + pair('STORAGE', 'disk', '<div class="dc-side dc-left dc-disk-info"><span class="dc-k" style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'dc-model') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>',
        '<div class="dc-side dc-right dc-disk-perf">' + V('Active ' + d.disk.active, 'dc-pct') + bar(d.disk.activePct, '--w-disk', 'dc-bar') + '<em>Active time</em></div>', 'dc-wide')
      + '</div>');
  });

  // C. Centered — centered and symmetrical
  reg('centered', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="ct-hero ct-' + kind + '"><span class="ct-tag" style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>' + model(g, 'ct-model')
      + '<div class="ct-pct">' + V(g.usageText, 'ct-big') + '</div>' + bar(g.usagePct, '--w-' + kind, 'ct-bar') + '<div class="ct-specs">' + specs4(g) + '</div></section>';
    const cell = (label, main, sub, color) => '<div class="ct-cell"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + V(main, 'ct-cell-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('ct', 'centered', p,
      '<div class="ct-head">' + status(d) + nameTag(ctx, 'ct-name') + '<span class="aw-time">' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="ct-main">' + hero('cpu', d.cpu) + '<div class="ct-div"></div>' + hero('gpu', d.gpu) + '</div>'
      + '<div class="ct-foot">'
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up + ' ↓' + d.net.down, 'Up / Down', 'net')
      + cell('DISK', d.disk.modelShort, 'Active ' + d.disk.active + ' · R ' + d.disk.read + ' · W ' + d.disk.write, 'disk')
      + cell('POWER', 'PL1 ' + d.power.pl1 + ' · PL2 ' + d.power.pl2, 'Long / Short', 'power')
      + '</div>');
  });

  // C. Grid Data — metric grid
  reg('grid-data', function (entry, p, d, ctx) {
    return shell('gd', 'grid-data', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="gd-table-wrap"><table class="gd-table-proc"><thead><tr><th>Component</th><th>Model</th><th>Load</th><th>Clock</th><th>Temp</th><th>Power</th><th>Voltage</th></tr></thead>'
      + '<tbody><tr><td><b style="color:var(--w-cpu)">CPU</b></td><td>' + esc(d.cpu.model) + '</td><td><b>' + esc(d.cpu.usageText) + '</b></td><td>' + esc(d.cpu.clock) + '</td><td>' + esc(d.cpu.temp) + '</td><td>' + esc(d.cpu.power) + '</td><td>' + esc(d.cpu.voltage) + '</td></tr>'
      + '<tr><td><b style="color:var(--w-gpu)">GPU</b></td><td>' + esc(d.gpu.model) + '</td><td><b>' + esc(d.gpu.usageText) + '</b></td><td>' + esc(d.gpu.clock) + '</td><td>' + esc(d.gpu.temp) + '</td><td>' + esc(d.gpu.power) + '</td><td>' + esc(d.gpu.voltage) + '</td></tr></tbody></table></div>'
      + '<div class="gd-table-wrap"><table class="gd-table-data"><thead><tr><th>Resource</th><th>Detail</th><th>Metric</th><th>Metric</th><th>Metric</th></tr></thead><tbody>'
      + '<tr><td><b style="color:var(--w-ram)">RAM</b></td><td>' + esc(d.ram.typeFreq || '—') + '</td><td><b>' + esc(d.ram.usedTotal) + '</b></td><td>' + esc(d.ram.pctText) + '</td><td>—</td></tr>'
      + '<tr><td><b style="color:var(--w-swap)">SWAP</b></td><td>Virtual memory</td><td><b>' + esc(d.swap.usedTotal) + '</b></td><td>' + esc(d.swap.pctText) + '</td><td>—</td></tr>'
      + '<tr><td><b style="color:var(--w-net)">NETWORK</b></td><td>Upload / Download</td><td><b>↑' + esc(d.net.up) + '</b></td><td><b>↓' + esc(d.net.down) + '</b></td><td>—</td></tr>'
      + '<tr><td><b style="color:var(--w-disk)">DISK</b></td><td>' + esc(d.disk.model) + '</td><td><b>Active ' + esc(d.disk.active) + '</b></td><td>Read ' + esc(d.disk.read) + '</td><td>Write ' + esc(d.disk.write) + '</td></tr>'
      + '<tr><td><b style="color:var(--w-power)">CPU LIMITS</b></td><td>Long / short term</td><td><b>PL1 ' + esc(d.power.pl1) + '</b></td><td><b>PL2 ' + esc(d.power.pl2) + '</b></td><td>—</td></tr>'
      + '</tbody></table></div>');
  });

  // C. Offset — asymmetrical layout
  reg('offset', function (entry, p, d, ctx) {
    const proc = (kind, g) => '<section class="of-card of-proc of-' + kind + '" style="--rc:var(--w-' + kind + ')"><div class="of-p-h"><span class="of-tag">' + kind.toUpperCase() + '</span>' + model(g, 'of-model') + V(g.usageText, 'of-pct') + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'of-bar') + '<div class="of-specs">' + specs4(g) + '</div></section>';
    return shell('of', 'offset', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="of-grid"><div class="of-col of-col-a">'
      + proc('cpu', d.cpu)
      + '<div class="of-duo">'
      + '<div class="of-card of-small" style="--rc:var(--w-ram)"><span class="of-k">RAM</span>' + V(d.ram.usedTotal, 'of-v') + V(d.ram.pctText, 'of-v2') + '<em>' + esc(d.ram.typeFreq || '—') + '</em>' + bar(d.ram.pctValue, '--w-ram', 'of-bar') + '</div>'
      + '<div class="of-card of-small of-drop" style="--rc:var(--w-swap)"><span class="of-k">SWAP</span>' + V(d.swap.usedTotal, 'of-v') + V(d.swap.pctText, 'of-v2') + '<em>Virtual memory</em>' + bar(d.swap.pctValue, '--w-swap', 'of-bar') + '</div>'
      + '</div>'
      + '<div class="of-card of-net" style="--rc:var(--w-net)"><span class="of-k">NETWORK</span><div class="of-two">' + V('↑' + d.net.up, 'of-v') + V('↓' + d.net.down, 'of-v') + '</div><em>Upload / Download</em></div>'
      + '</div><div class="of-col of-col-b">'
      + proc('gpu', d.gpu)
      + '<div class="of-card of-disk" style="--rc:var(--w-disk)"><div class="of-disk-h"><span class="of-k">DISK</span>' + model(d.disk, 'of-model') + '</div><div class="of-two">' + V('Active ' + d.disk.active, 'of-v') + V('Read ' + d.disk.read, 'of-v') + V('Write ' + d.disk.write, 'of-v') + '</div>' + bar(d.disk.activePct, '--w-disk', 'of-bar') + '</div>'
      + '<div class="of-card of-power" style="--rc:var(--w-power)"><span class="of-k">CPU POWER LIMITS</span><div class="of-two">' + V('PL1 ' + d.power.pl1, 'of-v') + V('PL2 ' + d.power.pl2, 'of-v') + '</div><em>Long / short term</em></div>'
      + '</div></div>');
  });
})();
