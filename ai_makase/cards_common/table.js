// カードのテーブル（ハイ＆ロー・タロット共通）
// ・Blenderで作ったシャッフル動画を「テーブル」にして、最後に残った山札からカードを配る
// ・座標は動画と同じ 540×960。山札の上面は x175〜365・y304〜520（実測）
export const DECK = { x: 270, y: 412, w: 190, h: 216 };
const BASE = new URL('.', import.meta.url).href;

// 画面の高さに合わせて拡大（細い画面は左右を切る。広い画面は左右が夜の色）
export function fit() {
  const st = document.getElementById('stage'), s = innerHeight / 960;
  st.style.transform = `translate(${(innerWidth - 540 * s) / 2}px,0) scale(${s})`;
}
addEventListener('resize', fit);

// 効果音（コードで合成）：配るシュッ、めくるパタッ
let ac;
function ctx() { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); return ac; }
export function sfx(kind) {
  try {
    const a = ctx(), t = a.currentTime, len = kind === 'deal' ? 0.16 : 0.07;
    const b = a.createBuffer(1, Math.floor(a.sampleRate * len), a.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) { const x = i / d.length; d[i] = (Math.random() * 2 - 1) * (kind === 'deal' ? Math.sin(Math.PI * x) * (1 - x) : Math.exp(-x * 9)); }
    const src = a.createBufferSource(); src.buffer = b;
    const f = a.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = kind === 'deal' ? 3200 : 1800; f.Q.value = kind === 'deal' ? 0.6 : 1.4;
    const g = a.createGain(); g.gain.value = kind === 'deal' ? 0.35 : 0.9;
    src.connect(f).connect(g).connect(a.destination); src.start(t);
  } catch (e) {}
}

// シャッフル動画を流す。終わると、最後のコマ（山札）がそのまま残る
const NAMES = { riffle: 'リフルシャッフル', hindu: 'ヒンズーシャッフル', overhand: 'オーバーハンドシャッフル', faro: 'ファローシャッフル', wash_tarot: 'ウォッシュ（タロットの混ぜ方）' };
export function playShuffle(name) {
  ctx();
  return new Promise(res => {
    const v = document.getElementById('vid'), p = document.querySelector('#stage .poster'), lab = document.querySelector('.shufname');
    v.src = `${BASE}shuffle_${name}.mp4`; v.currentTime = 0;
    lab.textContent = NAMES[name] || ''; lab.classList.add('on');
    let done = false;
    const end = () => { if (done) return; done = true; p.src = `${BASE}table_${name}.jpg`; v.classList.remove('on'); lab.classList.remove('on'); res(); };
    v.onended = end; v.onerror = end;
    v.play().then(() => v.classList.add('on')).catch(() => { v.muted = true; v.play().then(() => v.classList.add('on')).catch(end); });
    setTimeout(end, 9000);
  });
}

// 山札から1枚配る：滑り出て（伏せたまま）→起き上がる。open() でめくる
export function deal({ x, y, w, h, back, front, rev = false }) {
  const c = document.createElement('div'); c.className = 'card flat';
  c.innerHTML = `<div class="f back" style="background-image:url(${back})"></div><div class="f front" style="background-image:url(${front})"></div>`;
  const pos = (cx, cy, ww, hh) => Object.assign(c.style, { left: cx - ww / 2 + 'px', top: cy - hh / 2 + 'px', width: ww + 'px', height: hh + 'px' });
  pos(DECK.x, DECK.y, DECK.w, DECK.h); c.style.opacity = '0';
  document.querySelector('.layer').appendChild(c);
  new Image().src = front;  // めくる前に読み込んでおく
  requestAnimationFrame(() => requestAnimationFrame(() => { c.style.opacity = '1'; pos(x, y, w, h); c.classList.replace('flat', 'up'); sfx('deal'); }));
  c.open = () => { c.classList.remove('up'); c.classList.add('open'); if (rev) c.classList.add('rev'); sfx('flip'); };
  c.moveTo = (nx, ny) => pos(nx, ny, w, h);
  c.drop = () => { c.style.opacity = '0'; setTimeout(() => c.remove(), 350); };
  return c;
}
export const wait = ms => new Promise(r => setTimeout(r, ms));
