/* AMO Monitor — Layout Lab, part 3 (Oversized → Mini Blocks). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, status, nameTag, paletteStyle, bar, levelLine } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val) {
    return '<span class="aw-spec"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }
  function specs4(g) { return spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage); }
  const model = (g, cls) => '<span class="' + (cls || '') + '" title="' + esc(g.model) + '">' + esc(g.model) + '</span>';

  // C. Oversized — larger utilization values
  reg('oversized', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="ov-hero ov-' + kind + '">'
      + '<div class="ov-top"><span class="ov-tag" style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>' + model(g, 'ov-model') + '</div>'
      + '<div class="ov-big">' + V(g.usageText, 'ov-big-v') + '</div>' + bar(g.usagePct, '--w-' + kind, 'ov-bar') + '<div class="ov-specs">' + specs4(g) + '</div></section>';
    const tile = (label, main, sub, color, cls) => '<div class="ov-tile ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(main, 'ov-tile-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('ov', 'oversized', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="ov-grid"><div class="ov-left">' + hero('cpu', d.cpu) + hero('gpu', d.gpu) + '</div><div class="ov-side">'
      + tile('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + tile('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + tile('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + tile('CPU LIMITS', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '<div class="ov-tile ov-disk" style="--rc:var(--w-disk)"><span>DISK</span>' + model(d.disk, 'ov-disk-model') + V('Active ' + d.disk.active, 'ov-tile-v') + bar(d.disk.activePct, '--w-disk', 'ov-bar') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>'
      + '</div></div>');
  });

  // C. Terminal View — terminal-inspired view
  reg('terminal-view', function (entry, p, d, ctx) {
    const tr = (cells, cls) => '<div class="tv-tr ' + (cls || '') + '">' + cells.map((c, i) => '<span class="tv-td tv-td-' + i + '">' + c + '</span>').join('') + '</div>';
    return '<div class="aw tv" data-render="terminal-view" style="' + paletteStyle(p) + '">'
      + '<div class="tv-window"><div class="tv-title"><span class="tv-path">monitor://local/snapshot</span>' + status(d) + '</div>'
      + '<div class="tv-body">'
      + '<div class="tv-prompt"><span class="tv-dollar">$</span> monitor --snapshot --verbose ' + nameTag(ctx, 'tv-name') + '</div>'
      + '<div class="tv-table">'
      + tr(['DEV', 'MODEL', 'LOAD', 'CLOCK', 'TEMP', 'POWER', 'VOLT'], 'tv-head')
      + tr(['<b class="tv-c-cpu">CPU</b>', esc(d.cpu.model), '<b>' + esc(d.cpu.usageText) + '</b>', esc(d.cpu.clock), esc(d.cpu.temp), esc(d.cpu.power), esc(d.cpu.voltage)])
      + tr(['<b class="tv-c-gpu">GPU</b>', esc(d.gpu.model), '<b>' + esc(d.gpu.usageText) + '</b>', esc(d.gpu.clock), esc(d.gpu.temp), esc(d.gpu.power), esc(d.gpu.voltage)])
      + tr(['<b class="tv-c-ram">RAM</b>', esc(d.ram.usedTotal + (d.ram.typeFreq ? ' ' + d.ram.typeFreq : '')), '<b>' + esc(d.ram.pctText) + '</b>', '—', '—', '—', '—'])
      + tr(['<b class="tv-c-swap">SWP</b>', esc(d.swap.usedTotal), '<b>' + esc(d.swap.pctText) + '</b>', '—', '—', '—', '—'])
      + tr(['<b class="tv-c-net">NET</b>', 'up ↑' + esc(d.net.up), '<b>↓' + esc(d.net.down) + '</b>', '—', '—', '—', '—'])
      + tr(['<b class="tv-c-disk">DSK</b>', esc(d.disk.model), '<b>' + esc(d.disk.active) + '</b>', 'R ' + esc(d.disk.read), 'W ' + esc(d.disk.write), '—', '—'])
      + tr(['<b class="tv-c-power">PWR</b>', 'CPU power limits', '<b>PL1 ' + esc(d.power.pl1) + '</b>', 'PL2 ' + esc(d.power.pl2), '—', '—', '—'])
      + '</div>'
      + '<div class="tv-foot"><span><i></i> feed healthy</span><span>updated ' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="tv-prompt tv-prompt-last"><span class="tv-dollar">$</span> <span class="tv-caret"></span></div>'
      + '</div></div></div>';
  });

  // C. Four Stats — four compact metrics
  reg('four-stats', function (entry, p, d, ctx) {
    const stat = (label, color, pct, pctText, sub) => '<div class="fs-stat" style="--rc:var(--w-' + color + ')"><span class="fs-k">' + esc(label) + '</span>' + V(pctText, 'fs-big') + bar(pct, '--w-' + color, 'fs-bar') + '<em>' + esc(sub) + '</em></div>';
    const card = (label, color, body, cls) => '<section class="fs-card ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><h4>' + esc(label) + '</h4>' + body + '</section>';
    return shell('fs', 'four-stats', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="fs-stats">'
      + stat('CPU', 'cpu', d.cpu.usagePct, d.cpu.usageText, d.cpu.model)
      + stat('GPU', 'gpu', d.gpu.usagePct, d.gpu.usageText, d.gpu.model)
      + stat('RAM', 'ram', d.ram.pctValue, d.ram.pctText, d.ram.usedTotal)
      + stat('SWAP', 'swap', d.swap.pctValue, d.swap.pctText, d.swap.usedTotal)
      + '</div>'
      + '<div class="fs-lower">'
      + card('CPU HARDWARE', 'cpu', model(d.cpu, 'fs-model') + '<div class="fs-specs">' + specs4(d.cpu) + '</div>')
      + card('GPU HARDWARE', 'gpu', model(d.gpu, 'fs-model') + '<div class="fs-specs">' + specs4(d.gpu) + '</div>')
      + card('STORAGE', 'disk', model(d.disk, 'fs-model') + '<div class="fs-specs">' + spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div>')
      + card('NETWORK & POWER', 'net', '<div class="fs-specs">' + spec('Upload', '↑' + d.net.up) + spec('Download', '↓' + d.net.down) + spec('PL1', d.power.pl1) + spec('PL2', d.power.pl2) + '</div>')
      + '</div>');
  });

  // C. Top Accent — cards with colored top edges
  reg('top-accent', function (entry, p, d, ctx) {
    const card = (label, color, body, cls) => '<article class="ta-card ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="ta-h"><span>' + esc(label) + '</span></div>' + body + '</article>';
    const hero = (kind, g) => card(kind.toUpperCase(), kind, '<div class="ta-model" title="' + esc(g.model) + '">' + esc(g.model) + '</div><div class="ta-hero-row">' + V(g.usageText, 'ta-pct') + '<div class="ta-bar-wrap">' + bar(g.usagePct, '--w-' + kind) + '</div></div><div class="ta-specs">' + specs4(g) + '</div>', 'ta-hero ta-' + kind);
    return shell('ta', 'top-accent', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="ta-grid">'
      + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + card('RAM', 'ram', '<div class="ta-v">' + V(d.ram.usedTotal, 'ta-val') + V(d.ram.pctText, 'ta-val ta-val2') + '</div><div class="ta-specs">' + (d.ram.typeFreq ? '<em>' + esc(d.ram.typeFreq) + '</em>' : '') + '</div>' + bar(d.ram.pctValue, '--w-ram', 'ta-bar'))
      + card('SWAP', 'swap', '<div class="ta-v">' + V(d.swap.usedTotal, 'ta-val') + V(d.swap.pctText, 'ta-val ta-val2') + '</div>' + bar(d.swap.pctValue, '--w-swap', 'ta-bar'))
      + card('NETWORK', 'net', '<div class="ta-v">' + V('↑' + d.net.up, 'ta-val') + V('↓' + d.net.down, 'ta-val ta-val2') + '</div><div class="ta-specs"><em>Upload / Download</em></div>')
      + card('POWER LIMITS', 'power', '<div class="ta-v">' + V('PL1 ' + d.power.pl1, 'ta-val') + V('PL2 ' + d.power.pl2, 'ta-val ta-val2') + '</div><div class="ta-specs"><em>Long / short term</em></div>')
      + card('DISK', 'disk', '<div class="ta-disk-h">' + model(d.disk, 'ta-model') + '</div><div class="ta-disk-row"><span><em>Active</em>' + V(d.disk.active, 'ta-val') + '</span><span><em>Read</em>' + V(d.disk.read, 'ta-val') + '</span><span><em>Write</em>' + V(d.disk.write, 'ta-val') + '</span></div>' + bar(d.disk.activePct, '--w-disk', 'ta-bar'), 'ta-wide')
      + '</div>');
  });

  // C. Side Metrics — value beside hardware details
  reg('side-metrics', function (entry, p, d, ctx) {
    const card = (color, info, values, cls) => '<section class="sm-card ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="sm-info">' + info + '</div><div class="sm-values">' + values + '</div></section>';
    const proc = (kind, g) => card(kind, '<span class="sm-tag">' + kind.toUpperCase() + '</span>' + model(g, 'sm-model') + '<div class="sm-specs">' + specs4(g) + '</div>',
      '<div class="sm-v-main">' + V(g.usageText, 'sm-big') + '</div><span class="sm-v-k">Utilization</span>' + bar(g.usagePct, '--w-' + kind, 'sm-bar'), 'sm-proc');
    const pair = (label, val, sub, color) => '<div class="sm-pair"><div><span class="sm-k" style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + (sub ? '<em>' + esc(sub) + '</em>' : '') + '</div>' + V(val, 'sm-pair-v') + '</div>';
    return shell('sm', 'side-metrics', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="sm-grid"><div class="sm-col">'
      + proc('cpu', d.cpu)
      + card('ram', '<span class="sm-k" style="color:var(--w-ram)">RAM</span><b>' + esc(d.ram.usedTotal) + '</b><em>' + esc(d.ram.typeFreq || '—') + '</em>', '<span class="sm-big2">' + esc(d.ram.pctText) + '</span><span class="sm-v-k">In use</span>' + bar(d.ram.pctValue, '--w-ram', 'sm-bar'))
      + card('net', '<span class="sm-k" style="color:var(--w-net)">NETWORK</span><b>Upload / Download</b><em>Current transfer rate</em>', '<span class="sm-big2 sm-big2-sm">' + esc('↑' + d.net.up) + '</span><span class="sm-big2 sm-big2-sm">' + esc('↓' + d.net.down) + '</span>')
      + card('power', '<span class="sm-k" style="color:var(--w-power)">CPU POWER LIMITS</span><b>Long / short term</b><em>PL1 &amp; PL2</em>', '<span class="sm-big2 sm-big2-sm">' + esc('PL1 ' + d.power.pl1) + '</span><span class="sm-big2 sm-big2-sm">' + esc('PL2 ' + d.power.pl2) + '</span>')
      + '</div><div class="sm-col">'
      + proc('gpu', d.gpu)
      + card('swap', '<span class="sm-k" style="color:var(--w-swap)">SWAP</span><b>' + esc(d.swap.usedTotal) + '</b><em>Virtual memory</em>', '<span class="sm-big2">' + esc(d.swap.pctText) + '</span><span class="sm-v-k">In use</span>' + bar(d.swap.pctValue, '--w-swap', 'sm-bar'))
      + card('disk', '<span class="sm-k" style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'sm-model') + '<div class="sm-specs">' + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div>', '<span class="sm-big2 sm-big2-sm">' + esc(d.disk.active) + '</span><span class="sm-v-k">Active time</span>' + bar(d.disk.activePct, '--w-disk', 'sm-bar'))
      + '</div></div>');
  });

  // C. Split Number — separated value and description
  reg('split-number', function (entry, p, d, ctx) {
    const row = (color, num, desc, cls) => '<div class="sn-row ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><div class="sn-num">' + num + '</div><div class="sn-desc">' + desc + '</div></div>';
    const desc = (label, title, specs) => '<span class="sn-label">' + esc(label) + '</span><h4>' + title + '</h4>' + (specs || '');
    return shell('sn', 'split-number', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="sn-list">'
      + row('cpu', V(d.cpu.usageText, 'sn-big') + '<small>CPU load</small>', desc('PROCESSOR', model(d.cpu, 'sn-model'), '<div class="sn-specs">' + specs4(d.cpu) + '</div>'))
      + row('gpu', V(d.gpu.usageText, 'sn-big') + '<small>GPU load</small>', desc('GRAPHICS', model(d.gpu, 'sn-model'), '<div class="sn-specs">' + specs4(d.gpu) + '</div>'))
      + row('ram', V(d.ram.pctText, 'sn-big') + '<small>RAM in use</small>', desc('MEMORY', '<b>' + esc(d.ram.usedTotal) + '</b>', d.ram.typeFreq ? '<div class="sn-specs"><em>' + esc(d.ram.typeFreq) + '</em></div>' : ''))
      + row('swap', V(d.swap.pctText, 'sn-big') + '<small>SWAP in use</small>', desc('VIRTUAL MEMORY', '<b>' + esc(d.swap.usedTotal) + '</b>', ''))
      + row('net', V('↑' + d.net.up, 'sn-mid') + V('↓' + d.net.down, 'sn-mid') + '<small>Upload / Download</small>', desc('NETWORK', '<b>Current transfer rates</b>', ''))
      + row('disk', V(d.disk.active, 'sn-big') + '<small>Disk active</small>', desc('STORAGE', model(d.disk, 'sn-model'), '<div class="sn-specs">' + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div>'))
      + row('power', V('PL1 ' + d.power.pl1, 'sn-mid') + V('PL2 ' + d.power.pl2, 'sn-mid') + '<small>Power limits</small>', desc('CPU POWER LIMITS', '<b>Long term / short term</b>', ''))
      + '</div>');
  });

  // C. Mini Blocks — small metric blocks
  reg('mini-blocks', function (entry, p, d, ctx) {
    const b = (label, val, color, cls) => '<div class="mb-b ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span>' + V(val, 'mb-v') + '</div>';
    const m = (label, val, color) => '<div class="mb-b mb-model" style="--rc:var(--w-' + color + ')"><span>' + esc(label) + '</span><b title="' + esc(val) + '">' + esc(val) + '</b></div>';
    return shell('mb', 'mini-blocks', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="mb-grid">'
      + m('CPU', d.cpu.model, 'cpu') + b('CPU load', d.cpu.usageText, 'cpu') + b('Clock', d.cpu.clock, 'cpu') + b('Temp', d.cpu.temp, 'cpu') + b('Power', d.cpu.power, 'cpu') + b('Voltage', d.cpu.voltage, 'cpu')
      + m('GPU', d.gpu.model, 'gpu') + b('GPU load', d.gpu.usageText, 'gpu') + b('Clock', d.gpu.clock, 'gpu') + b('Temp', d.gpu.temp, 'gpu') + b('Power', d.gpu.power, 'gpu') + b('Voltage', d.gpu.voltage, 'gpu')
      + m('RAM', d.ram.usedTotal, 'ram') + b('RAM used', d.ram.pctText, 'ram') + b('Memory', d.ram.typeFreq || '—', 'ram') + b('SWAP', d.swap.usedTotal, 'swap') + b('SWAP used', d.swap.pctText, 'swap')
      + b('PL1', d.power.pl1, 'power') + b('PL2', d.power.pl2, 'power')
      + b('Upload', '↑' + d.net.up, 'net') + b('Download', '↓' + d.net.down, 'net')
      + m('Disk', d.disk.model, 'disk') + b('Active', d.disk.active, 'disk') + b('Read', d.disk.read, 'disk') + b('Write', d.disk.write, 'disk')
      + '</div>');
  });
})();
