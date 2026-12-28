/* AMO Monitor — Original Layouts, part B (Side Rail, Meter Focus, Flat Minimal). */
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

  // B. Side Rail — main information plus side rail
  reg('side-rail', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="sr-card sr-' + kind + '">'
      + '<div class="sr-card-h"><span class="sr-tag">' + kind.toUpperCase() + '</span>' + V(g.usageText, 'sr-pct') + '</div>'
      + '<div class="sr-model" title="' + esc(g.model) + '">' + esc(g.model) + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'sr-bar')
      + '<div class="sr-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div></section>';
    const railItem = (label, main, sub, color) => '<div class="sr-r-item"><span class="sr-r-k" style="color:var(--w-' + color + ')">' + esc(label) + '</span>'
      + V(main, 'sr-r-v') + '<em>' + esc(sub) + '</em></div>';
    return shell('sr', 'side-rail', p,
      '<aside class="sr-rail"><span class="sr-rail-dot"></span><span class="sr-rail-status">ONLINE</span>' + nameTag(ctx, 'sr-rail-name') + '</aside>'
      + '<div class="sr-main">'
      + '<div class="sr-top">' + hero('cpu', d.cpu) + hero('gpu', d.gpu) + '</div>'
      + '<div class="sr-disk"><div class="sr-disk-h"><span class="sr-tag">DISK</span><span class="sr-model" title="' + esc(d.disk.model) + '">' + esc(d.disk.model) + '</span></div>'
      + '<div class="sr-disk-row">' + spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</div>'
      + bar(d.disk.activePct, '--w-disk', 'sr-bar') + '</div>'
      + '</div>'
      + '<aside class="sr-side">'
      + railItem('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + railItem('SWAP', d.swap.usedTotal, d.swap.pctText, 'swap')
      + railItem('NETWORK', '↑' + d.net.up, '↓' + d.net.down, 'net')
      + railItem('CPU LIMITS', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2, 'power')
      + '</aside>');
  });

  // B. Meter Focus — emphasis on utilization meters
  reg('meter-focus', function (entry, p, d, ctx) {
    const meter = (kind, g) => '<section class="mf-hero mf-' + kind + '">'
      + '<div class="mf-hero-h"><div><span class="mf-tag">' + kind.toUpperCase() + '</span><span class="mf-model" title="' + esc(g.model) + '">' + esc(g.model) + '</span></div>' + V(g.usageText, 'mf-pct') + '</div>'
      + '<div class="mf-track mf-track-lg">' + bar(g.usagePct, '--w-' + kind) + '</div>'
      + '<div class="mf-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div></section>';
    const small = (label, pct, val, sub, color) => '<div class="mf-cell"><div class="mf-cell-h"><span style="color:var(--w-' + color + ')">' + esc(label) + '</span>' + V(pct, 'mf-cell-v') + '</div>'
      + '<div class="mf-track">' + bar(pct, '--w-' + color) + '</div><em>' + esc(sub) + '</em></div>';
    const powerMax = Math.max(Number(d.power.pl1Num) || 0, Number(d.power.pl2Num) || 0, 1);
    return shell('mf', 'meter-focus', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="mf-heroes">' + meter('cpu', d.cpu) + meter('gpu', d.gpu) + '</div>'
      + '<div class="mf-grid">'
      + small('RAM', d.ram.pctValue, d.ram.pctText, d.ram.usedTotal + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''), 'ram')
      + small('SWAP', d.swap.pctValue, d.swap.pctText, d.swap.usedTotal, 'swap')
      + small('DISK ACTIVE · ' + d.disk.model, d.disk.activePct, d.disk.active, 'Read ' + d.disk.read + ' · Write ' + d.disk.write, 'disk')
      + '<div class="mf-cell mf-cell-net"><div class="mf-cell-h"><span style="color:var(--w-net)">NETWORK</span></div><div class="mf-net">' + V('↑' + d.net.up, 'mf-net-v') + V('↓' + d.net.down, 'mf-net-v') + '</div><em>Upload / Download</em></div>'
      + '<div class="mf-cell mf-cell-pwr"><div class="mf-cell-h"><span style="color:var(--w-power)">POWER LIMITS</span></div>'
      + '<div class="mf-pl"><span>PL1</span>' + bar(Number(d.power.pl1Num) / powerMax * 100 || 0, '--w-power') + V(d.power.pl1, 'mf-pl-v') + '</div>'
      + '<div class="mf-pl"><span>PL2</span>' + bar(Number(d.power.pl2Num) / powerMax * 100 || 0, '--w-power') + V(d.power.pl2, 'mf-pl-v') + '</div></div>'
      + '</div>');
  });

  // B. Flat Minimal — no frame or decoration
  reg('flat-minimal', function (entry, p, d, ctx) {
    const block = (label, color, html) => '<section class="fm-block"><h4 style="color:var(--w-' + color + ')">' + esc(label) + '</h4>' + html + '</section>';
    const chip = (kind, g) => '<div class="fm-chip"><div class="fm-chip-h"><span>' + kind.toUpperCase() + '</span><b title="' + esc(g.model) + '">' + esc(g.modelShort) + '</b></div>'
      + '<div class="fm-chip-main">' + V(g.usageText, 'fm-pct') + '<div class="fm-chip-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div></div></div>';
    return '<div class="aw fm" data-render="flat-minimal" style="' + paletteStyle(p) + '">'
      + '<div class="fm-head"><div>' + status(d) + nameTag(ctx, 'fm-name') + '</div><span class="aw-time">' + esc(d.updatedLabel) + '</span></div>'
      + '<div class="fm-grid">'
      + '<div class="fm-col fm-col-wide">' + block('PROCESSORS', 'accent', chip('cpu', d.cpu) + chip('gpu', d.gpu)) + block('STORAGE', 'disk',
        '<div class="fm-line"><b title="' + esc(d.disk.model) + '">' + esc(d.disk.model) + '</b><span>' + spec('Active', d.disk.active) + spec('Read', d.disk.read) + spec('Write', d.disk.write) + '</span></div>') + '</div>'
      + '<div class="fm-col">' + block('MEMORY', 'ram',
        '<div class="fm-line"><b>RAM</b><span>' + V(d.ram.usedTotal, 'fm-val') + V(d.ram.pctText) + '</span></div><div class="fm-sub">' + esc(d.ram.typeFreq || '—') + '</div>'
        + '<div class="fm-line"><b>SWAP</b><span>' + V(d.swap.usedTotal, 'fm-val') + V(d.swap.pctText) + '</span></div>') + block('NETWORK', 'net',
        '<div class="fm-line"><b>Upload</b><span>' + V('↑' + d.net.up, 'fm-val') + '</span></div><div class="fm-line"><b>Download</b><span>' + V('↓' + d.net.down, 'fm-val') + '</span></div>') + '</div>'
      + '<div class="fm-col">' + block('POWER LIMITS', 'power',
        '<div class="fm-line"><b>PL1</b><span>' + V(d.power.pl1, 'fm-val') + '</span></div><div class="fm-line"><b>PL2</b><span>' + V(d.power.pl2, 'fm-val') + '</span></div>')
      + block('AT A GLANCE', 'accent2',
        '<div class="fm-line"><b>CPU load</b><span>' + V(d.cpu.usageText, 'fm-val') + '</span></div><div class="fm-line"><b>GPU load</b><span>' + V(d.gpu.usageText, 'fm-val') + '</span></div><div class="fm-line"><b>RAM used</b><span>' + V(d.ram.pctText, 'fm-val') + '</span></div><div class="fm-line"><b>Disk active</b><span>' + V(d.disk.active, 'fm-val') + '</span></div>')
      + '</div></div></div>';
  });
})();
