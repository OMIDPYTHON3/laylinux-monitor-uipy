/* AMO Monitor — Original Layouts, part A (Big Readout → Terminal). */
(function () {
  'use strict';
  const U = window.AMOU;
  const registry = (window.AMO_RENDER = window.AMO_RENDER || {});
  const reg = (name, fn) => { registry[name] = fn; };
  const { esc, V, head, status, nameTag, paletteStyle, bar, asciiBar } = U;

  function shell(cls, key, p, inner) {
    return '<div class="aw ' + cls + '" data-render="' + key + '" style="' + paletteStyle(p) + '">' + inner + '</div>';
  }
  function spec(label, val, cls) {
    return '<span class="aw-spec ' + (cls || '') + '"><span class="aw-spec-k">' + esc(label) + '</span>' + V(val) + '</span>';
  }
  function meta(d) { return '<span class="aw-time">' + esc(d.updatedLabel) + '</span>'; }

  // B. Big Readout — large, readable values
  reg('big-readout', function (entry, p, d, ctx) {
    const hero = (kind, g) => '<section class="bo-hero bo-' + kind + '">'
      + '<div class="bo-hero-top"><span class="bo-tag">' + kind.toUpperCase() + '</span><span class="bo-model" title="' + esc(g.model) + '">' + esc(g.modelShort) + '</span></div>'
      + '<div class="bo-pct">' + V(g.usageText, 'bo-big') + '</div>'
      + '<div class="bo-meta">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Volt', g.voltage) + '</div>'
      + '</section>';
    const stat = (label, main, sub) => '<div class="bo-stat"><span class="bo-stat-k">' + esc(label) + '</span>' + V(main, 'bo-stat-v') + '<span class="bo-stat-s">' + esc(sub) + '</span></div>';
    return shell('bo', 'big-readout', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="bo-grid">' + hero('cpu', d.cpu) + hero('gpu', d.gpu) + '</div>'
      + '<div class="bo-strip">'
      + stat('RAM', d.ram.usedTotal, d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : ''))
      + stat('SWAP', d.swap.usedTotal, d.swap.pctText)
      + stat('NETWORK', '↑' + d.net.up + '  ↓' + d.net.down, 'Upload / Download')
      + stat('DISK', d.disk.modelShort, 'Active ' + d.disk.active + ' · R ' + d.disk.read + ' · W ' + d.disk.write)
      + stat('POWER', 'PL1 ' + d.power.pl1, 'PL2 ' + d.power.pl2)
      + '</div>');
  });

  // B. Horizontal — CPU and GPU side by side
  reg('horizontal', function (entry, p, d, ctx) {
    const gpuCard = (kind, g) => '<section class="hz-card hz-' + kind + '">'
      + '<div class="hz-head"><div><span class="hz-tag">' + kind.toUpperCase() + '</span><span class="hz-model" title="' + esc(g.model) + '">' + esc(g.model) + '</span></div>'
      + V(g.usageText, 'hz-pct') + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'hz-bar')
      + '<div class="hz-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div>'
      + '</section>';
    return shell('hz', 'horizontal', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="hz-main">' + gpuCard('cpu', d.cpu) + gpuCard('gpu', d.gpu) + '</div>'
      + '<div class="hz-strip">'
      + '<div class="hz-mini"><span>RAM</span>' + V(d.ram.usedTotal, 'hz-mini-v') + '<em>' + esc(d.ram.pctText + (d.ram.typeFreq ? ' · ' + d.ram.typeFreq : '')) + '</em></div>'
      + '<div class="hz-mini"><span>SWAP</span>' + V(d.swap.usedTotal, 'hz-mini-v') + '<em>' + esc(d.swap.pctText) + '</em></div>'
      + '<div class="hz-mini"><span>NETWORK</span>' + V('↑' + d.net.up + ' ↓' + d.net.down, 'hz-mini-v') + '<em>Up / Down</em></div>'
      + '<div class="hz-mini hz-wide"><span>DISK · ' + esc(d.disk.model) + '</span>' + V('Active ' + d.disk.active, 'hz-mini-v') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>'
      + '<div class="hz-mini"><span>POWER LIMITS</span>' + V('PL1 ' + d.power.pl1, 'hz-mini-v') + '<em>PL2 ' + esc(d.power.pl2) + '</em></div>'
      + '</div>');
  });

  // B. Vertical Stack — CPU and GPU stacked
  reg('vertical-stack', function (entry, p, d, ctx) {
    const row = (kind, g) => '<section class="vs-row vs-' + kind + '">'
      + '<div class="vs-id"><span class="vs-tag">' + kind.toUpperCase() + '</span><span class="vs-model" title="' + esc(g.model) + '">' + esc(g.model) + '</span></div>'
      + '<div class="vs-pct">' + V(g.usageText, 'vs-big') + '</div>'
      + '<div class="vs-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div>'
      + bar(g.usagePct, '--w-' + kind, 'vs-bar')
      + '</section>';
    return shell('vs', 'vertical-stack', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="vs-stack">' + row('cpu', d.cpu) + row('gpu', d.gpu) + '</div>'
      + '<div class="vs-foot">'
      + '<div><span>RAM</span>' + V(d.ram.usedTotal, 'vs-foot-v') + '<em>' + esc(d.ram.pctText) + (d.ram.typeFreq ? ' · ' + esc(d.ram.typeFreq) : '') + '</em></div>'
      + '<div><span>SWAP</span>' + V(d.swap.usedTotal, 'vs-foot-v') + '<em>' + esc(d.swap.pctText) + '</em></div>'
      + '<div><span>NETWORK</span>' + V('↑' + d.net.up + ' ↓' + d.net.down, 'vs-foot-v') + '<em>Up / Down</em></div>'
      + '<div class="vs-foot-wide"><span>DISK · ' + esc(d.disk.model) + '</span>' + V('Active ' + d.disk.active, 'vs-foot-v') + '<em>Read ' + esc(d.disk.read) + ' · Write ' + esc(d.disk.write) + '</em></div>'
      + '<div><span>POWER LIMITS</span>' + V('PL1 ' + d.power.pl1 + ' · PL2 ' + d.power.pl2, 'vs-foot-v') + '<em>Long / Short term</em></div>'
      + '</div>');
  });

  // B. Card Split — separate cards
  reg('card-split', function (entry, p, d, ctx) {
    const bigCard = (kind, g) => '<article class="cs-card cs-' + kind + ' cs-span2">'
      + '<div class="cs-card-h"><span><i style="background:var(--w-' + kind + ')"></i>' + kind.toUpperCase() + '</span><span class="cs-model" title="' + esc(g.model) + '">' + esc(g.model) + '</span></div>'
      + '<div class="cs-main">' + V(g.usageText, 'cs-pct') + '<div class="cs-specs">' + spec('Clock', g.clock) + spec('Temp', g.temp) + spec('Power', g.power) + spec('Voltage', g.voltage) + '</div></div>'
      + bar(g.usagePct, '--w-' + kind, 'cs-bar') + '</article>';
    return shell('cs', 'card-split', p,
      head(d, ctx, { right: meta(d) })
      + '<div class="cs-grid">'
      + bigCard('cpu', d.cpu) + bigCard('gpu', d.gpu)
      + '<article class="cs-card cs-ram"><div class="cs-card-h"><span><i style="background:var(--w-ram)"></i>RAM</span></div>' + V(d.ram.usedTotal, 'cs-val') + '<em>' + esc(d.ram.pctText) + '</em><small>' + esc(d.ram.typeFreq || 'Memory') + '</small>' + bar(d.ram.pctValue, '--w-ram', 'cs-bar') + '</article>'
      + '<article class="cs-card cs-swap"><div class="cs-card-h"><span><i style="background:var(--w-swap)"></i>SWAP</span></div>' + V(d.swap.usedTotal, 'cs-val') + '<em>' + esc(d.swap.pctText) + '</em><small>Virtual memory</small>' + bar(d.swap.pctValue, '--w-swap', 'cs-bar') + '</article>'
      + '<article class="cs-card cs-net"><div class="cs-card-h"><span><i style="background:var(--w-net)"></i>NETWORK</span></div>' + V('↑' + d.net.up, 'cs-val') + V('↓' + d.net.down, 'cs-val cs-val2') + '<small>Upload / Download</small></article>'
      + '<article class="cs-card cs-disk cs-span2"><div class="cs-card-h"><span><i style="background:var(--w-disk)"></i>DISK</span><span class="cs-model" title="' + esc(d.disk.model) + '">' + esc(d.disk.model) + '</span></div>'
      + '<div class="cs-disk-row"><span><small>Active</small>' + V(d.disk.active, 'cs-val') + bar(d.disk.activePct, '--w-disk', 'cs-bar') + '</span><span><small>Read</small>' + V(d.disk.read, 'cs-val') + '</span><span><small>Write</small>' + V(d.disk.write, 'cs-val') + '</span></div></article>'
      + '<article class="cs-card cs-power"><div class="cs-card-h"><span><i style="background:var(--w-power)"></i>CPU LIMITS</span></div>' + V('PL1 ' + d.power.pl1, 'cs-val') + V('PL2 ' + d.power.pl2, 'cs-val cs-val2') + '<small>Long / short term</small></article>'
      + '</div>');
  });

  // B. Terminal — terminal-inspired appearance
  reg('terminal', function (entry, p, d, ctx) {
    const row = (key, model, pct, barPct, specs, color) => '<div class="term-row">'
      + '<span class="term-key" style="color:var(--w-' + color + ')">' + esc(key) + '</span>'
      + '<span class="term-model" title="' + esc(model) + '">' + esc(model) + '</span>'
      + '<span class="term-ascii" aria-hidden="true">' + asciiBar(barPct, 10) + '</span>'
      + '<b class="term-pct">' + esc(pct) + '</b><span class="term-specs">' + esc(specs) + '</span></div>';
    return '<div class="aw term" data-render="terminal" style="' + paletteStyle(p) + '">'
      + '<div class="term-bar"><span class="term-dots"><i></i><i></i><i></i></span><span class="term-title">monitor --watch</span>' + status(d) + '</div>'
      + '<div class="term-body">'
      + '<div class="term-line"><span class="term-prompt">~$</span> status ' + nameTag(ctx, 'term-name') + '</div>'
      + row('CPU', d.cpu.model, d.cpu.usageText, d.cpu.usagePct, 'clk ' + d.cpu.clock + '  tmp ' + d.cpu.temp + '  pwr ' + d.cpu.power + '  volt ' + d.cpu.voltage, 'cpu')
      + row('GPU', d.gpu.model, d.gpu.usageText, d.gpu.usagePct, 'clk ' + d.gpu.clock + '  tmp ' + d.gpu.temp + '  pwr ' + d.gpu.power + '  volt ' + d.gpu.voltage, 'gpu')
      + row('RAM', d.ram.typeFreq || 'Memory', d.ram.pctText, d.ram.pctValue, 'used ' + d.ram.usedTotal, 'ram')
      + row('SWAP', 'virtual memory', d.swap.pctText, d.swap.pctValue, 'used ' + d.swap.usedTotal, 'swap')
      + '<div class="term-row term-row-sm"><span class="term-key" style="color:var(--w-net)">NET</span><span class="term-specs">upload <b>' + esc(d.net.up) + '</b>  download <b>' + esc(d.net.down) + '</b></span></div>'
      + '<div class="term-row term-row-sm"><span class="term-key" style="color:var(--w-disk)">DSK</span><span class="term-model" title="' + esc(d.disk.model) + '">' + esc(d.disk.model) + '</span><span class="term-specs">active <b>' + esc(d.disk.active) + '</b>  read <b>' + esc(d.disk.read) + '</b>  write <b>' + esc(d.disk.write) + '</b></span></div>'
      + '<div class="term-row term-row-sm"><span class="term-key" style="color:var(--w-power)">PWR</span><span class="term-specs">PL1 <b>' + esc(d.power.pl1) + '</b>  PL2 <b>' + esc(d.power.pl2) + '</b></span></div>'
      + '<div class="term-line term-cmd"><span class="term-prompt">~$</span> <span class="term-caret"></span></div>'
      + '</div></div>';
  });
})();
