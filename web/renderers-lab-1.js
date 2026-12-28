/* AMO Monitor — Layout Lab, part 1 (Hero Split → Iconless Tiles). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, paletteStyle, bar, ring } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val) {
    return '<span class="aw-spec"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }
  function specs4(g) { return spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage); }
  const model = (g, cls) => '<span class="' + (cls || '') + '" title="' + esc(g.model) + '">' + esc(g.model) + '</span>';

  // C. Hero Split — two large central readouts
  reg('hero-split', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="hs-hero hs-' + kind + '">'
      + '<span class="hs-tag" style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>'
      + model(g, 'hs-model') + '<div class="hs-pct">' + V(g.usageText, 'hs-big') + '</div>'
      + '<div class="hs-meter">' + bar(g.usagePct, '--w-' + kind) + '</div>'
      + '<div class="hs-specs">' + specs4(g) + '</div></section>';
    const foot = (label, main, sub, color) => '<div class="hs-stat"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + V(main, 'hs-stat-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('hs', 'hero-split', p,
      head(d, ctx, { cls: 'hs-head', right: meta(d) })
      + '<div class="hs-main">' + hero('cpu', d.cpu) + '<div class="hs-divider"></div>' + hero('gpu', d.gpu) + '</div>'
      + '<div class="hs-foot">'
      + foot('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + foot('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + foot('NETWORK', '↑' + d.net.up + ' ↓' + d.net.down, 'Up / Down', 'net')
      + foot('DISK', d.disk.model, 'Active ' + d.disk.active + ' · R ' + d.disk.read + ' · W ' + d.disk.write, 'disk')
      + foot('POWER', 'PL1 ' + d.power.pl1 + ' · PL2 ' + d.power.pl2, 'Long / Short', 'power')
      + '</div>');
  });

  // C. Soft Cards — soft elevated cards
  reg('soft-cards', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<article class="sc-card sc-hero sc-' + kind + '">'
      + '<div class="sc-card-h"><span class="sc-icon" style="color:var(--w-' + kind + ');background:color-mix(in srgb, var(--w-' + kind + ') 14%, transparent)">' + kind.charAt(0).toUpperCase() + '</span>'
      + '<div><b>' + kind.toUpperCase() + '</b>' + model(g, 'sc-model') + '</div>' + V(g.usageText, 'sc-pct') + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'sc-bar') + '<div class="sc-specs">' + specs4(g) + '</div></article>';
    const icon = (char, color) => '<span class="sc-icon" style="color:var(--w-' + color + ');background:color-mix(in srgb, var(--w-' + color + ') 14%, transparent)">' + char + '</span>';
    return shell('sc', 'soft-cards', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="sc-grid">'
      + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + '<article class="sc-card sc-sm sc-ram"><div class="sc-card-h">' + icon('R', 'ram') + '<div><b>RAM</b>' + model(d.ram, 'sc-model') + '</div>' + V(d.ram.pctText, 'sc-pct-s') + '</div>'
      + '<div class="sc-used">' + V(d.ram.usedTotal, 'sc-used-v') + '<em>' + esc(d.ram.typeFreq || '—') + '</em></div>' + bar(d.ram.pctValue, '--w-ram', 'sc-bar') + '</article>'
      + '<article class="sc-card sc-sm sc-swap"><div class="sc-card-h">' + icon('S', 'swap') + '<div><b>SWAP</b><span class="sc-model">Virtual memory</span></div>' + V(d.swap.pctText, 'sc-pct-s') + '</div>'
      + V(d.swap.usedTotal, 'sc-used-v') + bar(d.swap.pctValue, '--w-swap', 'sc-bar') + '</article>'
      + '<article class="sc-card sc-sm sc-power"><div class="sc-card-h">' + icon('P', 'power') + '<div><b>CPU POWER</b><span class="sc-model">Limits</span></div></div>'
      + '<div class="sc-two">' + spec('PL1', d.power.pl1) + spec('PL2', d.power.pl2) + '</div></article>'
      + '<article class="sc-card sc-sm sc-net"><div class="sc-card-h">' + icon('N', 'net') + '<div><b>NETWORK</b><span class="sc-model">Transfer</span></div></div>'
      + '<div class="sc-two">' + spec('Upload', '↑' + d.net.up) + spec('Download', '↓' + d.net.down) + '</div></article>'
      + '<article class="sc-card sc-wide sc-disk"><div class="sc-card-h">' + icon('D', 'disk') + '<div><b>DISK</b>' + model(d.disk, 'sc-model') + '</div>' + V(d.disk.active, 'sc-pct-s') + '</div>'
      + bar(d.disk.activePct, '--w-disk', 'sc-bar') + '<div class="sc-specs">' + spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div></article>'
      + '</div>');
  });

  // C. Dual Gauges — dual circular gauges
  reg('dual-gauges', function (entry, p, d, ctx) {
    const gauge = (kind, g) => '<div class="dg-gauge dg-' + kind + '">'
      + ring(g.usagePct, '--w-' + kind, 152, 12, 'dg-ring', '<span class="dg-ring-v">' + V(g.usageText, 'dg-ring-big') + '</span><span class="dg-ring-k">' + kind.toUpperCase() + '</span>')
      + model(g, 'dg-model') + '<div class="dg-specs">' + specs4(g) + '</div></div>';
    const tile = (label, main, sub, color) => '<div class="dg-tile"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + V(main, 'dg-tile-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('dg', 'dual-gauges', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="dg-main"><div class="dg-gauges">' + gauge('cpu', d.cpu) + gauge('gpu', d.gpu) + '</div>'
      + '<div class="dg-side">'
      + tile('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + tile('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + tile('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + tile('POWER LIMITS', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '<div class="dg-tile dg-disk"><div class="dg-disk-h"><span style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'dg-disk-model') + '</div>'
      + V('Active ' + d.disk.active, 'dg-tile-v') + bar(d.disk.activePct, '--w-disk', 'dg-bar') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>'
      + '</div></div>');
  });

  // C. Accent Rails — colored accent rails
  reg('accent-rails', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="ar-row ar-' + kind + '" style="--rc:var(--w-' + kind + ')">'
      + '<div class="ar-id"><span class="ar-tag">' + kind.toUpperCase() + '</span>' + model(g, 'ar-model') + '</div>'
      + V(g.usageText, 'ar-pct') + '<div class="ar-specs">' + specs4(g) + '</div>' + bar(g.usagePct, '--w-' + kind, 'ar-bar') + '</section>';
    const cell = (label, main, sub, color, cls) => '<div class="ar-cell ' + (cls || '') + '" style="--rc:var(--w-' + color + ')"><span class="ar-c-k">' + esc(label) + '</span>' + V(main, 'ar-c-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('ar', 'accent-rails', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="ar-grid">' + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + cell('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + cell('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + cell('NETWORK', '↑' + d.net.up + ' ↓' + d.net.down, 'Up / Down', 'net')
      + cell('POWER LIMITS', 'PL1 ' + d.power.pl1 + ' · PL2 ' + d.power.pl2, 'Long / Short term', 'power')
      + '<div class="ar-cell ar-disk" style="--rc:var(--w-disk)"><span class="ar-c-k">DISK</span><div class="ar-disk-h">' + model(d.disk, 'ar-disk-model') + V('Active ' + d.disk.active, 'ar-c-v') + '</div>'
      + bar(d.disk.activePct, '--w-disk', 'ar-bar') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>'
      + '</div>');
  });

  // C. Big Number — focus on the primary value
  reg('big-number', function (entry, p, d, ctx) {
    const tile = (label, main, sub, color) => '<div class="bn-tile"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + V(main, 'bn-tile-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('bn', 'big-number', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="bn-grid">'
      + '<section class="bn-primary"><span class="bn-k">CPU UTILIZATION</span><div class="bn-big">' + V(d.cpu.usageText, 'bn-big-v') + '</div>'
      + model(d.cpu, 'bn-model') + '<div class="bn-bar">' + bar(d.cpu.usagePct, '--w-cpu') + '</div><div class="bn-specs">' + specs4(d.cpu) + '</div></section>'
      + '<div class="bn-side">'
      + '<section class="bn-gpu"><div class="bn-gpu-h"><div><span class="bn-k">GPU</span>' + model(d.gpu, 'bn-model') + '</div>' + V(d.gpu.usageText, 'bn-gpu-pct') + '</div>'
      + bar(d.gpu.usagePct, '--w-gpu', 'bn-gpu-bar') + '<div class="bn-specs">' + specs4(d.gpu) + '</div></section>'
      + '<div class="bn-tiles">' + tile('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram') + tile('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap') + tile('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net') + tile('POWER', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power') + '</div>'
      + '</div></div>'
      + '<div class="bn-disk"><span class="bn-k" style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'bn-model') + '<span class="bn-disk-item">' + spec('Active', d.disk.active) + '</span><span class="bn-disk-item">' + spec('Read', d.disk.read) + '</span><span class="bn-disk-item">' + spec('Write', d.disk.write) + '</span>' + bar(d.disk.activePct, '--w-disk', 'bn-disk-bar') + '</div>');
  });

  // C. Iconless Tiles — compact metric tiles
  reg('iconless-tiles', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<article class="it-tile it-hero it-' + kind + '"><div class="it-h"><span style="color:var(--w-' + kind + ')">' + kind.toUpperCase() + '</span>' + model(g, 'it-model') + '</div>'
      + '<div class="it-main">' + V(g.usageText, 'it-pct') + '<div class="it-specs">' + specs4(g) + '</div></div>' + bar(g.usagePct, '--w-' + kind, 'it-bar') + '</article>';
    const tile = (label, main, sub, color) => '<article class="it-tile it-sm"><div class="it-h"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span></div>' + V(main, 'it-v') + '<em>' + esc(sub) + '</em></article>';
    return shell('it', 'iconless-tiles', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="it-grid">'
      + hero('cpu', d.cpu) + hero('gpu', d.gpu)
      + tile('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + tile('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + tile('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + tile('POWER', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '<article class="it-tile it-disk"><div class="it-h"><span style="color:var(--w-disk)">DISK</span>' + model(d.disk, 'it-model') + '</div>'
      + '<div class="it-disk-row"><span><em>Active</em>' + V(d.disk.active, 'it-v') + '</span><span><em>Read</em>' + V(d.disk.read, 'it-v') + '</span><span><em>Write</em>' + V(d.disk.write, 'it-v') + '</span>' + bar(d.disk.activePct, '--w-disk', 'it-bar it-disk-bar') + '</div></article>'
      + '</div>');
  });
})();
