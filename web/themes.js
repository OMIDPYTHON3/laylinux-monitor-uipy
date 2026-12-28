/*
 * AMO Monitor — palette catalogue.
 * 20 dark colour themes (palette variants) plus the style palettes used by
 * named Ticker Strip variants. Loaded as a classic script; no build step.
 */
(function () {
  'use strict';

  function P(o) {
    const accent = o.accent || o.text || '#e5e7eb';
    const accent2 = o.accent2 || accent;
    return {
      bg: o.bg,
      bg2: o.bg2 || o.bg,
      surface: o.surface || o.bg2 || o.bg,
      surface2: o.surface2 || o.surface || o.bg2 || o.bg,
      border: o.border || '#343945',
      text: o.text || '#f5f7fb',
      muted: o.muted || '#98a2b3',
      accent,
      accent2,
      good: o.good || accent,
      cpu: o.cpu || accent,
      gpu: o.gpu || accent2,
      ram: o.ram || accent2,
      swap: o.swap || '#fbbf24',
      net: o.net || accent,
      disk: o.disk || accent2,
      power: o.power || o.swap || '#fde047',
    };
  }

  const THEMES = [
    { id: 'obsidian', name: 'Obsidian', description: 'Classic dark', palette: P({
      bg: '#090a0d', bg2: '#0d0f14', surface: '#12151c', surface2: '#191d27', border: '#272c38',
      text: '#f3f5f9', muted: '#8b93a5', accent: '#dfe4ee', accent2: '#9aa7bd', good: '#4ade9a',
      cpu: '#8fb4ff', gpu: '#b79cff', ram: '#58d6c5', swap: '#f3b45e', net: '#4cc9f0', disk: '#f48fb8', power: '#f6d35b' }) },
    { id: 'midnight-blue', name: 'Midnight Blue', description: 'Night blue', palette: P({
      bg: '#06101e', bg2: '#08172b', surface: '#0b1b30', surface2: '#10243e', border: '#1c3a5b',
      text: '#e8f2ff', muted: '#83a3c5', accent: '#4da3ff', accent2: '#7cc4ff', good: '#3ddc97',
      cpu: '#4da3ff', gpu: '#8b9dff', ram: '#2dd4bf', swap: '#fbbf24', net: '#38bdf8', disk: '#f472b6', power: '#facc15' }) },
    { id: 'graphite', name: 'Graphite', description: 'Neutral gray', palette: P({
      bg: '#101215', bg2: '#14171b', surface: '#191c21', surface2: '#22262d', border: '#30353e',
      text: '#f1f3f6', muted: '#9aa1ae', accent: '#d8dde6', accent2: '#aeb7c6', good: '#5ee6a8',
      cpu: '#e7ecf3', gpu: '#b9c0ce', ram: '#8fd3f4', swap: '#f6c76a', net: '#7dd3fc', disk: '#f2a7cf', power: '#f7dc6f' }) },
    { id: 'catppuccin', name: 'Catppuccin', description: 'Soft mocha', palette: P({
      bg: '#11111b', bg2: '#151520', surface: '#181825', surface2: '#1e1e2e', border: '#313244',
      text: '#cdd6f4', muted: '#a6adc8', accent: '#cba6f7', accent2: '#f5c2e7', good: '#a6e3a1',
      cpu: '#89b4fa', gpu: '#cba6f7', ram: '#94e2d5', swap: '#f9e2af', net: '#74c7ec', disk: '#f5c2e7', power: '#fab387' }) },
    { id: 'nord', name: 'Nord', description: 'Scandinavian cool', palette: P({
      bg: '#242933', bg2: '#2b313d', surface: '#343b49', surface2: '#3b4252', border: '#4c566a',
      text: '#eceff4', muted: '#a4adbf', accent: '#88c0d0', accent2: '#81a1c1', good: '#a3be8c',
      cpu: '#88c0d0', gpu: '#b48ead', ram: '#8fbcbb', swap: '#ebcb8b', net: '#81a1c1', disk: '#d8dee9', power: '#ebcb8b' }) },
    { id: 'dracula', name: 'Dracula', description: 'Vivid purple', palette: P({
      bg: '#191a2a', bg2: '#1f2030', surface: '#282a36', surface2: '#323444', border: '#44475a',
      text: '#f8f8f2', muted: '#a7abc0', accent: '#bd93f9', accent2: '#ff79c6', good: '#50fa7b',
      cpu: '#8be9fd', gpu: '#bd93f9', ram: '#50fa7b', swap: '#f1fa8c', net: '#8be9fd', disk: '#ff79c6', power: '#ffb86c' }) },
    { id: 'matrix', name: 'Matrix', description: 'Terminal green', palette: P({
      bg: '#020905', bg2: '#04100a', surface: '#06160d', surface2: '#0a2113', border: '#14532d',
      text: '#d9ffe4', muted: '#72b88a', accent: '#22ff88', accent2: '#7dffb3', good: '#22ff88',
      cpu: '#38ff93', gpu: '#8affbd', ram: '#22ff88', swap: '#c6ff5e', net: '#5fffe0', disk: '#a8ff60', power: '#e9ff70' }) },
    { id: 'amber', name: 'Amber', description: 'Warm amber', palette: P({
      bg: '#120d06', bg2: '#1a1208', surface: '#20170b', surface2: '#2b1f0f', border: '#4a3518',
      text: '#fff4dc', muted: '#bba27a', accent: '#ffb020', accent2: '#ffd166', good: '#f6c453',
      cpu: '#ffb020', gpu: '#ff8f3f', ram: '#ffd166', swap: '#ffc857', net: '#ffa94d', disk: '#ff6b6b', power: '#ffe066' }) },
    { id: 'crimson', name: 'Crimson', description: 'Deep red', palette: P({
      bg: '#120708', bg2: '#1a090b', surface: '#200c0f', surface2: '#2c1115', border: '#54202a',
      text: '#fff0f2', muted: '#c39aa2', accent: '#ff4d5e', accent2: '#ff858d', good: '#ff8a5c',
      cpu: '#ff5c6c', gpu: '#ff9f6e', ram: '#ff7a90', swap: '#ffc857', net: '#6ecbff', disk: '#ff5c8a', power: '#ffd166' }) },
    { id: 'ocean', name: 'Ocean', description: 'Oceanic blue', palette: P({
      bg: '#04121b', bg2: '#061b28', surface: '#082230', surface2: '#0c2c3e', border: '#16455c',
      text: '#e6f8ff', muted: '#85b0c4', accent: '#22c7e8', accent2: '#4fd1ff', good: '#34d399',
      cpu: '#38bdf8', gpu: '#818cf8', ram: '#2dd4bf', swap: '#fbbf24', net: '#22d3ee', disk: '#f472b6', power: '#fde047' }) },
    { id: 'violet', name: 'Violet', description: 'Deep violet', palette: P({
      bg: '#100a1e', bg2: '#180e2e', surface: '#1d1235', surface2: '#281a46', border: '#412a70',
      text: '#f3edff', muted: '#ad9cc9', accent: '#a855f7', accent2: '#c084fc', good: '#86efac',
      cpu: '#b18cff', gpu: '#e879f9', ram: '#7dd3fc', swap: '#fcd34d', net: '#67e8f9', disk: '#f9a8d4', power: '#fde68a' }) },
    { id: 'paper-dark', name: 'Paper Dark', description: 'High contrast', palette: P({
      bg: '#000000', bg2: '#050505', surface: '#0b0b0b', surface2: '#151515', border: '#444444',
      text: '#ffffff', muted: '#c9c9c9', accent: '#ffffff', accent2: '#f0f0f0', good: '#8bff7a',
      cpu: '#ffffff', gpu: '#f2f2f2', ram: '#ffffff', swap: '#e8e8e8', net: '#ffffff', disk: '#f2f2f2', power: '#ffffff' }) },
    { id: 'slate', name: 'Slate', description: 'Blue-gray', palette: P({
      bg: '#121922', bg2: '#18222e', surface: '#1d2937', surface2: '#263445', border: '#3a4c61',
      text: '#eef4fa', muted: '#98aabd', accent: '#8fb3d9', accent2: '#b4cbe4', good: '#7dd3a8',
      cpu: '#8fb3d9', gpu: '#a5b4fc', ram: '#7dd3fc', swap: '#f7c873', net: '#67e8f9', disk: '#f0a6ca', power: '#f7dd7a' }) },
    { id: 'cyber', name: 'Cyber', description: 'Neon cyber', palette: P({
      bg: '#050510', bg2: '#0a0720', surface: '#0f0b24', surface2: '#171033', border: '#33206b',
      text: '#f7f2ff', muted: '#9d8cc7', accent: '#00f0ff', accent2: '#ff2bd6', good: '#39ff88',
      cpu: '#00f0ff', gpu: '#ff2bd6', ram: '#9d6bff', swap: '#ffe600', net: '#00e5ff', disk: '#ff5cf4', power: '#eaff00' }) },
    { id: 'forest', name: 'Forest', description: 'Forest green', palette: P({
      bg: '#07120c', bg2: '#0b1a12', surface: '#0f2118', surface2: '#153021', border: '#234b35',
      text: '#ecfbf1', muted: '#96b8a3', accent: '#57d68a', accent2: '#9be7b5', good: '#57d68a',
      cpu: '#6ee7a0', gpu: '#b5e48c', ram: '#4fd1c5', swap: '#e9c46a', net: '#76c893', disk: '#f4a261', power: '#ffd166' }) },
    { id: 'ice', name: 'Ice', description: 'Icy blue', palette: P({
      bg: '#071521', bg2: '#0a1f30', surface: '#0d273b', surface2: '#12344d', border: '#23506e',
      text: '#ecf8ff', muted: '#96b9d0', accent: '#8bdcff', accent2: '#c4eeff', good: '#7ef0d1',
      cpu: '#8bdcff', gpu: '#a5c8ff', ram: '#7ef0d1', swap: '#ffe29a', net: '#79e2ff', disk: '#d9b8ff', power: '#fff0b3' }) },
    { id: 'minimal-mono', name: 'Minimal Mono', description: 'Monochrome', palette: P({
      bg: '#0d0d0d', bg2: '#111111', surface: '#151515', surface2: '#1d1d1d', border: '#3a3a3a',
      text: '#f5f5f5', muted: '#a3a3a3', accent: '#f5f5f5', accent2: '#d4d4d4', good: '#f5f5f5',
      cpu: '#fafafa', gpu: '#d4d4d4', ram: '#e5e5e5', swap: '#a3a3a3', net: '#f5f5f5', disk: '#d4d4d4', power: '#e5e5e5' }) },
    { id: 'rose-gold', name: 'Rose Gold', description: 'Rose-gold', palette: P({
      bg: '#170f12', bg2: '#21151a', surface: '#281a20', surface2: '#35222a', border: '#583843',
      text: '#fff3f5', muted: '#c9a6b1', accent: '#f2b8b5', accent2: '#e8b48a', good: '#f0c9a0',
      cpu: '#f4b6b0', gpu: '#e8b48a', ram: '#f7d1c4', swap: '#ffd28a', net: '#b8d8e8', disk: '#e6a6c8', power: '#ffe0a3' }) },
    { id: 'solarized', name: 'Solarized', description: 'Solarized palette', palette: P({
      bg: '#00212b', bg2: '#002b36', surface: '#073642', surface2: '#0b4654', border: '#2a5a68',
      text: '#eee8d5', muted: '#93a1a1', accent: '#268bd2', accent2: '#2aa198', good: '#859900',
      cpu: '#268bd2', gpu: '#6c71c4', ram: '#2aa198', swap: '#b58900', net: '#2aa198', disk: '#d33682', power: '#cb4b16' }) },
    { id: 'compact-neon', name: 'Compact Neon', description: 'Compact neon accents', palette: P({
      bg: '#07090f', bg2: '#0c1018', surface: '#10151f', surface2: '#171e2b', border: '#263245',
      text: '#f2f7ff', muted: '#8fa0b8', accent: '#7cffcb', accent2: '#5ca8ff', good: '#7cffcb',
      cpu: '#5ca8ff', gpu: '#b78cff', ram: '#7cffcb', swap: '#ffe066', net: '#4de1ff', disk: '#ff7ad9', power: '#ffe066' }) },
  ].map((t) => Object.assign(t, { family: 'themes', familyLabel: 'Themes', kind: 'theme' }));

  // Palettes that belong to named Ticker Strip styles rather than the
  // standalone theme collection. Selecting one of those styles selects its
  // palette too; choosing a theme afterwards still re-colours the structure.
  const SPECIAL_THEMES = [
    { id: 'ticker-monochrome-dark', name: 'Monochrome Dark', palette: P({
      bg: '#0c0c0d', bg2: '#111113', surface: '#151517', surface2: '#1d1d20', border: '#35353a',
      text: '#f2f2f3', muted: '#9b9ba1', accent: '#e8e8ea', accent2: '#c5c5ca', good: '#e8e8ea',
      cpu: '#f2f2f3', gpu: '#c5c5ca', ram: '#e0e0e3', swap: '#a8a8ae', net: '#f2f2f3', disk: '#c5c5ca', power: '#e0e0e3' }) },
    { id: 'ticker-deep-cyan', name: 'Deep Cyan', palette: P({
      bg: '#05121a', bg2: '#071b27', surface: '#0a2332', surface2: '#0e2e41', border: '#164960',
      text: '#e9fbff', muted: '#83b3c6', accent: '#22d3ee', accent2: '#38bdf8', good: '#2dd4bf',
      cpu: '#22d3ee', gpu: '#38bdf8', ram: '#2dd4bf', swap: '#7dd3fc', net: '#67e8f9', disk: '#60a5fa', power: '#a5f3fc' }) },
    { id: 'ticker-midnight-purple', name: 'Midnight Purple', palette: P({
      bg: '#0c0a1b', bg2: '#12102b', surface: '#18143a', surface2: '#211a4a', border: '#3c2f78',
      text: '#f2edff', muted: '#9e91c8', accent: '#a78bfa', accent2: '#8b5cf6', good: '#7dd3fc',
      cpu: '#a78bfa', gpu: '#c084fc', ram: '#818cf8', swap: '#f0abfc', net: '#38bdf8', disk: '#d8b4fe', power: '#c4b5fd' }) },
    { id: 'ticker-forest-dark', name: 'Forest Dark', palette: P({
      bg: '#08120d', bg2: '#0b1a13', surface: '#0f2119', surface2: '#153024', border: '#28503b',
      text: '#eaf7ef', muted: '#8fb09e', accent: '#5fbf8a', accent2: '#86d6a8', good: '#6ddc9a',
      cpu: '#6ddc9a', gpu: '#9bcf8a', ram: '#58c9b9', swap: '#d9bf74', net: '#7ac89a', disk: '#d6a373', power: '#e2cd86' }) },
    { id: 'ticker-amber-night', name: 'Amber Night', palette: P({
      bg: '#151007', bg2: '#1d1609', surface: '#241b0d', surface2: '#302412', border: '#57401c',
      text: '#fff5df', muted: '#bfa67d', accent: '#fbbf24', accent2: '#f59e0b', good: '#facc15',
      cpu: '#fbbf24', gpu: '#fb923c', ram: '#fcd34d', swap: '#fde68a', net: '#f59e0b', disk: '#f97316', power: '#fde047' }) },
    { id: 'ticker-rose-graphite', name: 'Rose Graphite', palette: P({
      bg: '#151316', bg2: '#1b181c', surface: '#211d22', surface2: '#2b252c', border: '#463c45',
      text: '#f8f1f3', muted: '#b3a2a9', accent: '#f2a7b9', accent2: '#d8b08c', good: '#e8c1a0',
      cpu: '#f2a7b9', gpu: '#d8b08c', ram: '#e6c4d2', swap: '#e9c99a', net: '#c7c9d6', disk: '#e3a6c0', power: '#f3d7ae' }) },
    { id: 'ticker-nord-night', name: 'Nord Night', palette: P({
      bg: '#1b212b', bg2: '#222936', surface: '#2a3240', surface2: '#333c4c', border: '#4a5568',
      text: '#edf1f7', muted: '#9eabbe', accent: '#88c0d0', accent2: '#81a1c1', good: '#a3be8c',
      cpu: '#88c0d0', gpu: '#b48ead', ram: '#8fbcbb', swap: '#ebcb8b', net: '#81a1c1', disk: '#d8dee9', power: '#ebcb8b' }) },
    { id: 'ticker-dracula-night', name: 'Dracula Night', palette: P({
      bg: '#141522', bg2: '#1b1c2d', surface: '#232536', surface2: '#2e3046', border: '#464a66',
      text: '#f8f8f2', muted: '#a3a8c0', accent: '#bd93f9', accent2: '#8be9fd', good: '#50fa7b',
      cpu: '#8be9fd', gpu: '#bd93f9', ram: '#50fa7b', swap: '#f1fa8c', net: '#8be9fd', disk: '#ff79c6', power: '#ffb86c' }) },
  ].map((t) => ({ id: t.id, name: t.name, palette: t.palette, special: true }));

  window.AMO_THEMES = THEMES;
  window.AMO_SPECIAL_THEMES = SPECIAL_THEMES;
})();
