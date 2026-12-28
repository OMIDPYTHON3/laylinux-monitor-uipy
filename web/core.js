/*
 * AMO Monitor — shared formatting, data mapping and tiny UI primitives used
 * by every widget renderer. Exposes `window.AMOU`.
 */
(function () {
  'use strict';

  const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ESC[c]);
  const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
  const clamp = (n) => Math.max(0, Math.min(100, isNum(n) ? n : 0));
  const trim = (n, d) => {
    if (!isNum(n)) return '—';
    return String(Number(n.toFixed(d)));
  };

  function unitize(text) {
    const raw = String(text == null || text === '' ? '—' : text);
    const m = raw.match(/^([↑↓]?[\d.,]+(?:\/[\d.,]+)?)(\s?(?:[A-Za-z%°][A-Za-z0-9/°. -]*))$/);
    if (!m) return esc(raw);
    return esc(m[1]) + '<span class="aw-u">' + esc(m[2]) + '</span>';
  }

  const V = (text, cls) => '<span class="aw-val ' + (cls || '') + '">' + unitize(text) + '</span>';
  const K = (text, cls) => '<span class="aw-key ' + (cls || '') + '">' + esc(text) + '</span>';

  // ---------------------------------------------------------------------
  // Data formatting
  // ---------------------------------------------------------------------
  function fmtRate(bps) {
    if (!isNum(bps)) return '—';
    const abs = Math.abs(bps);
    const K = 1024;
    const units = [['GB/s', K * K * K], ['MB/s', K * K], ['KB/s', K], ['B/s', 1]];
    for (const [unit, size] of units) {
      if (abs >= size || unit === 'B/s') {
        const n = bps / size;
        const d = Math.abs(n) >= 100 ? 0 : Math.abs(n) >= 10 ? 1 : 2;
        return trim(n, d) + ' ' + unit;
      }
    }
    return '—';
  }
  function fmtGHz(mhz) {
    if (!isNum(mhz)) return '—';
    if (mhz >= 1000) return trim(mhz / 1000, 2) + ' GHz';
    return Math.round(mhz) + ' MHz';
  }
  const fmtTemp = (c) => isNum(c) ? Math.round(c) + '°C' : '—';
  function fmtPower(w) {
    if (!isNum(w)) return '—';
    return (Math.abs(w) >= 100 ? String(Math.round(w)) : trim(w, 1)) + ' W';
  }
  const fmtVolt = (v) => isNum(v) ? v.toFixed(3) + ' V' : '—';
  const fmtPct = (v) => isNum(v) ? Math.round(clamp(v)) + '%' : '—';
  const gbNum = (bytes) => isNum(bytes) ? trim(bytes / 1073741824, 1) : '—';
  function fmtUsedTotal(used, total) {
    if (!isNum(used) || !isNum(total)) return '—';
    return gbNum(used) + '/' + gbNum(total) + ' GB';
  }
  const pctOf = (used, total) => (isNum(used) && isNum(total) && total > 0) ? clamp(used / total * 100) : null;

  function shortCpuModel(name) {
    const s = String(name || '').trim();
    if (!s) return 'CPU';
    const intel = s.match(/i[3579][- ]?\d{4,5}[A-Z]{0,3}/i);
    if (intel) return intel[0].replace(/\s+/g, '-');
    const ryzen = s.match(/Ryzen\s+(?:AI\s+)?\d\s+\w+\s+\d{3,4}[A-Z]*/i);
    if (ryzen) return ryzen[0].replace(/\s+/g, ' ');
    return s.length > 24 ? s.slice(0, 23) + '…' : s;
  }
  function shortGpuModel(name) {
    const s = String(name || '').trim();
    if (!s) return '—';
    const model = s.match(/(?:RTX|GTX|RX)\s*\d{3,4}(?:\s?(?:Ti|SUPER|XTX|XT))?/i)
      || s.match(/(?:Arc|Quadro|Tesla)\s*[A-Z]?\d{3,4}/i);
    if (model) return model[0].replace(/\s+/g, ' ').toUpperCase().replace(/\bTI\b/g, 'Ti').replace(/\bSUPER\b/g, 'Super');
    const cleaned = s.replace(/NVIDIA|GeForce|AMD|Intel\(R\)|Radeon(?:\(TM\))?|Graphics/gi, '').replace(/\s+/g, ' ').trim();
    const out = cleaned || s;
    return out.length > 24 ? out.slice(0, 23) + '…' : out;
  }
  function combineDisk(d) {
    const man = String(d.manufacturer || d.vendor || '').trim();
    const model = String(d.model || d.name || '').trim();
    if (!model) return man || 'Disk';
    if (!man || /^(ata|nvme|scsi|usb)$/i.test(man) || model.toLowerCase().includes(man.toLowerCase())) return model;
    return man + ' ' + model;
  }
  const truncate = (s, n) => { s = String(s || ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; };

  function timeLabel(ts) {
    const d = isNum(ts) ? new Date(ts > 1e12 ? ts : ts * 1000) : new Date();
    if (Number.isNaN(d.getTime())) return '';
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  }

  function mapSnapshot(snap) {
    snap = snap || {};
    const cpu = snap.cpu || {};
    const mem = snap.memory || {};
    const gpus = Array.isArray(snap.gpu) ? snap.gpu : [];
    const gpu = gpus[0] || {};
    const net = snap.network || {};
    const disk = snap.disk || {};
    const devices = Array.isArray(disk.devices) ? disk.devices : [];
    const dev = devices.find((x) => x && !x.removable) || devices[0] || {};
    const hasGpu = gpus.length > 0;
    const ramPct = isNum(mem.used) && isNum(mem.total) && mem.total > 0 ? mem.used / mem.total * 100 : null;
    const swapPct = isNum(mem.swap_used) && isNum(mem.swap_total) && mem.swap_total > 0 ? mem.swap_used / mem.swap_total * 100 : null;
    const memType = mem.type || mem.memory_type || '';
    const memFreq = mem.freq_mhz || mem.memory_freq_mhz || mem.speed_mhz || null;
    const typeFreq = [memType, isNum(memFreq) ? Math.round(memFreq) + ' MHz' : ''].filter(Boolean).join(' ');
    const diskModel = combineDisk(dev);
    const cpuModel = String(cpu.model || '').trim() || 'CPU';
    const gpuModel = hasGpu ? (String(gpu.name || '').trim() || 'GPU') : 'No GPU';
    return {
      status: snap && snap.cpu ? 'ONLINE' : 'OFFLINE',
      updatedAt: snap.ts || Date.now(),
      updatedLabel: timeLabel(snap.ts || Date.now()),
      cpu: {
        model: cpuModel, modelShort: shortCpuModel(cpuModel),
        usage: isNum(cpu.usage) ? clamp(cpu.usage) : null, usagePct: clamp(cpu.usage),
        usageText: fmtPct(cpu.usage), clock: fmtGHz(cpu.freq_mhz), temp: fmtTemp(cpu.temp),
        power: fmtPower(cpu.power_w), voltage: fmtVolt(cpu.voltage), cores: cpu.count || null,
      },
      gpu: {
        present: hasGpu, model: gpuModel, modelShort: hasGpu ? shortGpuModel(gpuModel) : 'GPU',
        usage: hasGpu && isNum(gpu.usage) ? clamp(gpu.usage) : null, usagePct: hasGpu ? clamp(gpu.usage) : 0,
        usageText: hasGpu ? fmtPct(gpu.usage) : '—', clock: hasGpu ? fmtGHz(gpu.freq_mhz) : '—',
        temp: hasGpu ? fmtTemp(gpu.temp) : '—', power: hasGpu ? fmtPower(gpu.power_w) : '—',
        voltage: hasGpu ? fmtVolt(gpu.voltage) : '—',
      },
      ram: {
        usedTotal: fmtUsedTotal(mem.used, mem.total), pctValue: clamp(ramPct), pctText: fmtPct(ramPct),
        typeFreq: typeFreq,
      },
      swap: {
        usedTotal: fmtUsedTotal(mem.swap_used, mem.swap_total), pctValue: clamp(swapPct), pctText: fmtPct(swapPct),
      },
      net: { up: fmtRate(net.up_bps), down: fmtRate(net.down_bps), upNum: isNum(net.up_bps) ? net.up_bps : null, downNum: isNum(net.down_bps) ? net.down_bps : null },
      disk: {
        model: diskModel, modelShort: truncate(diskModel, 24),
        active: fmtPct(dev.active_percent), activePct: clamp(dev.active_percent),
        read: fmtRate(disk.read_bps), write: fmtRate(disk.write_bps),
      },
      power: {
        pl1: fmtPower(cpu.pl1_w), pl2: fmtPower(cpu.pl2_w),
        pl1Num: cpu.pl1_w, pl2Num: cpu.pl2_w,
        pl1Text: fmtPower(cpu.pl1_w), pl2Text: fmtPower(cpu.pl2_w),
      },
    };
  }

  // Preview-only sample values from the design handoff.
  const GiB = 1073741824;
  function demoSnapshot() {
    return {
      ts: Date.now(), version: 'preview',
      cpu: { model: 'i5-12400', usage: 50, freq_mhz: 3800, temp: 44, power_w: 34, voltage: 1.182, pl1_w: 60, pl2_w: 90, count: 6 },
      gpu: [{ name: 'RTX 3080', usage: 99, freq_mhz: 2100, temp: 66, power_w: 77, voltage: 1.011 }],
      memory: { total: 16 * GiB, used: 12 * GiB, swap_total: 2 * GiB, swap_used: 1 * GiB, type: 'DDR4', freq_mhz: 3200 },
      network: { up_bps: 108 * 1024, down_bps: 451 * 1024 },
      disk: { read_bps: 50 * 1048576, write_bps: 10 * 1048576, devices: [{ name: 'nvme0n1', manufacturer: 'Samsung', model: '980 PRO', active_percent: 35 }] },
    };
  }

  // ---------------------------------------------------------------------
  // DOM-string primitives
  // ---------------------------------------------------------------------
  function paletteStyle(p) {
    p = p || {};
    const map = {
      bg: '--w-bg', bg2: '--w-bg2', surface: '--w-surface', surface2: '--w-surface2', border: '--w-border',
      text: '--w-text', muted: '--w-muted', accent: '--w-accent', accent2: '--w-accent2', good: '--w-good',
      cpu: '--w-cpu', gpu: '--w-gpu', ram: '--w-ram', swap: '--w-swap', net: '--w-net', disk: '--w-disk', power: '--w-power',
    };
    return Object.keys(map).map((k) => map[k] + ':' + (p[k] || '#888')).join(';');
  }

  function status(d, cls) {
    const on = d.status === 'ONLINE';
    return '<span class="aw-status ' + (on ? 'is-online' : 'is-offline') + ' ' + (cls || '') + '"><i></i><span>' + esc(d.status) + '</span></span>';
  }
  function nameTag(ctx, cls) {
    return ctx && ctx.name ? '<span class="aw-name ' + (cls || '') + '">' + esc(ctx.name) + '</span>' : '';
  }
  function head(d, ctx, opts) {
    opts = opts || {};
    return '<div class="aw-head ' + (opts.cls || '') + '">'
      + '<div class="aw-head-l">' + status(d, opts.statusCls) + nameTag(ctx) + '</div>'
      + (opts.right ? '<div class="aw-head-r">' + opts.right + '</div>' : '')
      + '</div>';
  }
  function bar(pct, colorVar, cls) {
    return '<span class="aw-bar ' + (cls || '') + '"><i style="width:' + clamp(pct) + '%;background:var(' + colorVar + ')"></i></span>';
  }
  function ring(pct, colorVar, size, stroke, cls, inner) {
    return '<div class="aw-ring ' + (cls || '') + '" style="--p:' + (clamp(pct) * 3.6) + 'deg;--rc:var(' + colorVar + ');--sz:' + size + 'px;--rt:' + stroke + 'px">'
      + '<div class="aw-ring-in">' + (inner || '') + '</div></div>';
  }
  function levelLine(pct, colorVar) {
    const y = (24 - clamp(pct) / 100 * 19).toFixed(1);
    return '<svg class="aw-line" viewBox="0 0 120 28" preserveAspectRatio="none" aria-hidden="true">'
      + '<line x1="0" y1="25" x2="120" y2="25" stroke="currentColor" stroke-opacity=".18" stroke-width="1.5"/>'
      + '<line x1="0" y1="' + y + '" x2="120" y2="' + y + '" stroke="var(' + colorVar + ')" stroke-width="2.4" stroke-linecap="round"/>'
      + '<circle cx="113" cy="' + y + '" r="3.2" fill="var(' + colorVar + ')"/></svg>';
  }
  function asciiBar(pct, width) {
    width = width || 10;
    const n = Math.round(clamp(pct) / 100 * width);
    return '[' + '#'.repeat(n) + '-'.repeat(width - n) + ']';
  }

  // Groups shared by the one-line family (Ticker Strip, One-Line, Ultra Compact, Inline Rail).
  function lineGroups(d, opts) {
    opts = opts || {};
    const short = !!opts.shortLabels;
    const model = (full, shown, cls) => '<span class="lg-model ' + (cls || '') + '" title="' + esc(full) + '">' + esc(shown || full || '—') + '</span>';
    const pair = (label, val, strong) => '<span class="lg-pair"><span class="lg-mini">' + esc(label) + '</span>' + V(val, strong ? 'lg-strong' : '') + '</span>';
    return [
      { k: 'cpu', c: 'cpu', html: '<span class="lg-key" style="--c:var(--w-cpu)">CPU</span>' + model(d.cpu.model, d.cpu.modelShort)
          + V(d.cpu.usageText, 'lg-strong') + V(d.cpu.clock) + V(d.cpu.temp) + V(d.cpu.power) + V(d.cpu.voltage) },
      { k: 'gpu', c: 'gpu', html: '<span class="lg-key" style="--c:var(--w-gpu)">GPU</span>' + model(d.gpu.model, d.gpu.modelShort)
          + V(d.gpu.usageText, 'lg-strong') + V(d.gpu.clock) + V(d.gpu.temp) + V(d.gpu.power) + V(d.gpu.voltage) },
      { k: 'ram', c: 'ram', html: '<span class="lg-key" style="--c:var(--w-ram)">RAM</span>' + V(d.ram.usedTotal, 'lg-strong')
          + V(d.ram.pctText) + (d.ram.typeFreq ? '<span class="lg-model lg-type">' + esc(d.ram.typeFreq) + '</span>' : '') },
      { k: 'swap', c: 'swap', html: '<span class="lg-key" style="--c:var(--w-swap)">SWAP</span>' + V(d.swap.usedTotal) + V(d.swap.pctText, 'lg-strong') },
      { k: 'net', c: 'net', html: '<span class="lg-key" style="--c:var(--w-net)">NET</span>' + V('↑' + d.net.up, 'lg-strong') + V('↓' + d.net.down, 'lg-strong') },
      { k: 'disk', c: 'disk', html: '<span class="lg-key" style="--c:var(--w-disk)">DISK</span>' + model(d.disk.model, d.disk.modelShort)
          + pair(short ? 'Act' : 'Active', d.disk.active, false) + pair(short ? 'R' : 'Read', d.disk.read, false) + pair(short ? 'W' : 'Write', d.disk.write, false) },
      { k: 'pwr', c: 'power', html: '<span class="lg-key" style="--c:var(--w-power)">PWR</span>' + pair('PL1', d.power.pl1, false) + pair('PL2', d.power.pl2, false) },
    ];
  }

  window.AMOU = {
    esc, isNum, clamp, trim, unitize, V, K, fmtRate, fmtGHz, fmtTemp, fmtPower, fmtVolt, fmtPct,
    mapSnapshot, demoSnapshot, paletteStyle, status, nameTag, head, bar, ring, levelLine, asciiBar, lineGroups,
  };
})();
