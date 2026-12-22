/* Awakening: a drive through Charlie's year at Dartmouth, then a night crossing out of Germany.
   Hold to go; let go and it coasts. World units: 1000 = the height of the screen.
   Two worlds: the road (autumn, winter, spring) and the harbour, joined by a slow fade. */
(() => {
  'use strict';
  const canvas = document.getElementById('world');
  const ctx = canvas.getContext('2d', { alpha: false });
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.documentElement;
  const DIR = 'assets/ride/', TILE = 1600;
  const load = (src) => { const im = new Image(); im.decoding = 'async'; im.src = DIR + src; return im; };
  const ready = (im) => im && im.complete && im.naturalWidth > 0;
  const layer = (name, width, depth) => ({ name, width, depth, tiles: [] });

  const worlds = {
    road: { from: 860, to: 10150, width: 11600, top: 430, back: layer('far', 6200, 0.34), main: layer('main', 11600, 1) },
    harbor: { from: 1150, to: 5350, width: 6400, top: 340, back: layer('harbor-far', 4000, 0.3), main: layer('harbor', 6400, 1) },
  };
  const sky = load('sky.webp'), car = load('car.webp'), wheel = load('wheel.webp'), launch = load('launch.webp');
  const near = Object.fromEntries(['weeds', 'fence', 'snow', 'pine', 'flowers'].map((n) => [n, load(`near-${n}.webp`)]));
  // Things right beside the road, in their own faster-moving layer: [what, where, size]
  const NEAR = 1.62;
  const beside = [['weeds', 250, 1], ['weeds', 1750, .8], ['fence', 2700, 1], ['fence', 3340, 1], ['weeds', 3800, 1], ['weeds', 4900, .9],
    ['snow', 6200, 1], ['pine', 7150, 1], ['snow', 8300, .9], ['snow', 9300, 1], ['pine', 9900, .9], ['snow', 10750, 1], ['pine', 12050, 1],
    ['flowers', 13200, 1], ['fence', 14300, 1], ['flowers', 14850, .9], ['flowers', 15700, 1], ['weeds', 16500, .8], ['flowers', 17200, 1]];

  const places = [
    { world: 'road', from: 2050, to: 2950, name: 'Hanover', text: 'New Hampshire, 1939' },
    { world: 'road', from: 4150, to: 5450, name: 'The pond', text: 'Hockey, in winter' },
    { world: 'road', from: 6300, to: 7150, name: 'Poker night', text: 'Psi Upsilon' },
    { world: 'road', from: 7600, to: 8250, name: 'Commencement', text: 'On the Green' },
    { world: 'harbor', from: 1250, to: 3100, name: 'The escape', text: 'Germany' },
  ];

  let world = 'road', next = 'road', curtain = 0;
  let x = worlds.road.from, v = 0, want = 0, lean = 0, lead = 0, roll = 0;
  let k = 1, W = 0, view = 0, t = 0, then = 0;

  const size = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(window.innerHeight * dpr);
    k = canvas.height / 1000;
    view = canvas.width / k;
  };
  window.addEventListener('resize', size);
  size();

  const clamp = (n, a = 0, b = 1) => Math.max(a, Math.min(b, n));
  const ramp = (n, a, b) => { const q = clamp((n - a) / (b - a)); return q * q * (3 - 2 * q); };
  const rand = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  const mix = (a, b, q) => `rgb(${a.map((c, i) => Math.round(c + (b[i] - c) * q)).join()})`;
  // How dark it is: dusk falls over poker night; the harbour is dark until dawn comes up near the far shore.
  const dark = () => (world === 'road' ? ramp(x, 5750, 6400) * (1 - ramp(x, 7250, 7800)) : 1 - ramp(x, 3500, 4900));

  function drawLayer(l, cam) {
    const left = cam * l.depth;
    for (let i = Math.max(0, Math.floor(left / TILE)); i * TILE < Math.min(l.width, left + view + TILE); i++) {
      const im = l.tiles[i] || (l.tiles[i] = load(`${l.name}-${i}.webp`));   // one tile ahead is always on its way
      if (!ready(im) || i * TILE > left + view) continue;
      ctx.drawImage(im, (i * TILE - left) * k, 0, Math.min(TILE, l.width - i * TILE) * k + 1, 1000 * k);
    }
  }

  function drawSky(cam) {
    const dawn = world === 'harbor' ? ramp(x, 3300, 5000) : 0;
    const g = ctx.createLinearGradient(0, 0, 0, 660 * k);
    g.addColorStop(0, mix([216, 226, 231], [206, 214, 228], dawn));
    g.addColorStop(1, mix([239, 233, 223], [248, 208, 172], dawn));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    if (!ready(sky)) return;
    const w = 1740, off = (cam * 0.12 + t * 5) % w;
    ctx.globalAlpha = 1 - dawn * 0.45;
    for (let sx = -off; sx < view; sx += w) ctx.drawImage(sky, sx * k, 0, w * k + 1, 646 * k);
    ctx.globalAlpha = 1;
  }

  /* --- the sedan --- */
  const CAR = 0.6, ROAD = 884;
  function drawCar(px) {
    if (!ready(car) || !ready(wheel)) return;
    const jolt = calm.matches ? 0 : (Math.sin(x / 13) + Math.sin(x / 31 + 1)) * clamp(Math.abs(v) / 420) * 0.9;
    const idle = calm.matches ? 0 : Math.sin(t * 21) * 0.25;
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, 'rgba(40,42,48,.5)'); g.addColorStop(0.6, 'rgba(40,42,48,.28)'); g.addColorStop(1, 'rgba(40,42,48,0)');
    ctx.save();                                                        // its shadow on the road
    ctx.translate(px * k, ROAD * k); ctx.scale(215 * k, 15 * k);
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 1, 0, 7); ctx.fill();
    ctx.restore();
    const hub = ROAD - 54 * CAR;
    ctx.save();
    ctx.translate(px * k, (hub + jolt + idle) * k);
    ctx.rotate(lean);                                                  // squats as it pulls away, dips as it slows
    ctx.drawImage(car, -330 * CAR * k, -240 * CAR * k, 660 * CAR * k, 244 * CAR * k);
    ctx.restore();
    for (const wx of [116, 508]) {
      ctx.save();
      ctx.translate((px + (wx - 330) * CAR) * k, hub * k);
      ctx.rotate(roll);
      ctx.drawImage(wheel, -60 * CAR * k, -60 * CAR * k, 120 * CAR * k, 120 * CAR * k);
      ctx.restore();
    }
  }

  function drawBeside(cam) {
    const s0 = view < 700 ? 0.72 : 1;
    for (const [name, nx, s] of beside) {
      const im = near[name], w = (name === 'snow' ? 800 : 660) * s * s0, px = nx - cam * NEAR;
      if (px > view || px + w < 0 || !ready(im)) continue;
      const h = 440 * s * s0;
      ctx.drawImage(im, px * k, (1004 - h) * k, w * k, h * k);
    }
  }

  /* --- the launch, and the water --- */
  const WATERLINE = 640, BOAT_Y = 836, BW = 620, BH = 262, BS = 0.64;
  function drawWater() {
    const g = ctx.createLinearGradient(0, 604 * k, 0, 1000 * k);
    const d = ramp(x, 3500, 5000);
    g.addColorStop(0, mix([190, 206, 214], [240, 212, 188], d)); g.addColorStop(0.4, mix([164, 186, 198], [184, 192, 196], d)); g.addColorStop(1, mix([118, 146, 164], [126, 152, 166], d));
    ctx.fillStyle = g;
    ctx.fillRect(0, 604 * k, canvas.width, canvas.height);
  }
  function ripples(cam, y0, y1) {
    ctx.lineCap = 'round';
    for (let r = 0; r < 26; r++) {
      const q = r / 25, y = 652 + Math.pow(q, 1.45) * 350;
      if (y < y0 || y >= y1) continue;
      const gap = 74 + q * 150;
      const left = cam * (1 + (y - WATERLINE) / 360 * 0.75) - t * (6 + q * 10);
      const bob = Math.sin(t * 1.1 + r * 1.7) * (0.6 + q * 2.4);
      ctx.lineWidth = Math.max(1, (0.9 + q * 1.5) * k);
      for (let i = Math.floor(left / gap) - 1; i * gap < left + view + gap; i++) {
        const h = rand(i * 13.7 + r * 91.3);
        if (h < 0.22) continue;
        const len = gap * (0.25 + rand(i * 3.1 + r) * 0.65), px = (i + rand(i + r * 7.7) * 0.8) * gap - left;
        const amp = (0.8 + q * 3.2) * (0.6 + h * 0.6) * (0.75 + 0.25 * Math.sin(t * 1.6 + i));
        const yy = y + bob + (h - 0.5) * 9 * (0.3 + q);
        ctx.strokeStyle = h > 0.62 ? `rgba(246,246,240,${0.30 + q * 0.28})` : `rgba(52,74,88,${0.20 + q * 0.20})`;
        ctx.beginPath();
        ctx.moveTo(px * k, yy * k);
        ctx.quadraticCurveTo((px + len * 0.25) * k, (yy - amp) * k, (px + len * 0.5) * k, yy * k);
        ctx.quadraticCurveTo((px + len * 0.75) * k, (yy + amp) * k, (px + len) * k, yy * k);
        ctx.stroke();
      }
    }
  }
  function drawLaunch(bx) {
    if (!ready(launch)) return;
    const still = calm.matches ? 0 : 1, sp = clamp(Math.abs(v) / worlds.harbor.top);
    const bob = still * (Math.sin(t * 1.4) * 3 + Math.sin(t * 5.2) * 1.6 * sp);
    const pitch = -sp * 0.045 + lean + still * (Math.sin(t * 1.1) * 0.012 + Math.sin(t * 5.2 + 1) * 0.008 * sp);
    const strips = 14, sh = BH / strips;
    ctx.save();
    for (let i = 0; i < strips; i++) {                                 // reflection, broken into sliding strips
      const q = i / strips;
      ctx.globalAlpha = 0.34 * Math.pow(1 - q, 1.2);
      ctx.save();
      ctx.translate((bx + Math.sin(t * 1.9 + i * 0.8) * (1.5 + q * 9)) * k, (BOAT_Y + 3 + (i + 1) * sh * BS * 0.6) * k);
      ctx.scale(1, -1);
      ctx.drawImage(launch, 0, (BH - (i + 1) * sh) / BH * launch.naturalHeight, launch.naturalWidth, launch.naturalHeight / strips, -BW * BS / 2 * k, 0, BW * BS * k, sh * BS * 0.6 * k + 1);
      ctx.restore();
    }
    ctx.restore();
    ctx.save();
    ctx.translate(bx * k, (BOAT_Y + bob) * k);
    ctx.rotate(pitch);
    ctx.drawImage(launch, -BW * BS / 2 * k, (-BH * BS + 9) * k, BW * BS * k, BH * BS * k);
    ctx.restore();
    ctx.lineCap = 'round';
    for (let i = 0; i < 20; i++) {                                     // water lapping along the hull
      const px = bx - 170 + i * 16, y = BOAT_Y + 4 + bob * 0.4 + Math.sin(t * 2.6 + i * 1.3) * 1.6;
      ctx.strokeStyle = i % 3 ? 'rgba(244,246,243,.75)' : 'rgba(58,82,96,.45)';
      ctx.lineWidth = (i % 3 ? 3.6 : 2) * k;
      ctx.beginPath(); ctx.moveTo(px * k, y * k); ctx.quadraticCurveTo((px + 10) * k, (y - 3 - sp * 3) * k, (px + 20) * k, y * k); ctx.stroke();
    }
    if (sp < 0.04) return;
    const dir = v < 0 ? -1 : 1;
    for (let i = 0; i < 40; i++) {                                     // the wake, spreading behind
      const age = (i * 22 + ((x * dir) % 22 + 22) % 22) * (0.35 + sp * 0.65), a = sp * 0.6 * (1 - i / 40);
      for (const side of [-0.3, 1]) {
        const wx = bx - dir * (168 + age), wy = BOAT_Y + 4 + age * 0.13 * side + Math.sin(i * 2.1 + t * 1.5) * 1.6;
        ctx.strokeStyle = i % 4 ? `rgba(246,247,243,${a})` : `rgba(56,80,94,${a * 0.7})`;
        ctx.lineWidth = (3.2 - i * 0.04) * k;
        ctx.beginPath(); ctx.moveTo(wx * k, wy * k); ctx.lineTo((wx - dir * (9 + rand(i) * 16)) * k, (wy + 0.8) * k); ctx.stroke();
      }
    }
  }

  /* --- weather: leaves, snow, petals --- */
  function drift(cam, amt, kind) {
    if (amt <= 0.01 || calm.matches) return;
    const snow = kind === 'snow', cols = kind === 'leaves' ? ['#c98f45', '#b96a42', '#d0aa5c', '#a85a40'] : ['#edc3ca', '#f4dcdc', '#e6afbd'];
    const n = (snow ? 150 : kind === 'leaves' ? 40 : 30) * amt * clamp(view / 1500, 0.45, 1.3), span = view + 200;
    for (let i = 0; i < n; i++) {
      const d = 0.8 + rand(i) * 1.1, fall = (snow ? 40 : 26) + rand(i + 9) * 36;
      const y = (rand(i * 2.3) * 1000 + t * fall) % 1000;
      const px = (((rand(i * 5.1) * span + Math.sin(t * 0.8 + i) * 30 - t * 18 - cam * d) % span) + span) % span - 100;
      ctx.globalAlpha = snow ? 0.9 : 0.85;
      ctx.fillStyle = snow ? '#fff' : cols[i % cols.length];
      ctx.save();
      ctx.translate(px * k, y * k);
      if (!snow) { ctx.rotate(Math.sin(t * 1.4 + i * 2) * 1.2); ctx.scale(1, 0.35 + 0.65 * Math.abs(Math.sin(t * 1.9 + i))); }
      ctx.beginPath();
      if (snow) ctx.arc(0, 0, 2.5 * d * k, 0, 7); else ctx.ellipse(0, 0, 6 * d * k, 3.3 * d * k, 0, 0, 7);
      ctx.fill();
      ctx.restore();
    }
    ctx.globalAlpha = 1;
  }

  /* --- night, and the lights in it --- */
  function glow(px, py, r, color, a, squash = 1) {
    if (px < -r || px > view + r) return;
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r * k);
    g.addColorStop(0, `rgba(${color},${a})`); g.addColorStop(0.4, `rgba(${color},${a * 0.4})`); g.addColorStop(1, `rgba(${color},0)`);
    ctx.save(); ctx.translate(px * k, py * k); ctx.scale(1, squash); ctx.fillStyle = g;
    ctx.fillRect(-r * k, -r * k, 2 * r * k, 2 * r * k); ctx.restore();
  }
  function shaft(px, py, angle, len, spread, color, a) {
    ctx.save(); ctx.translate(px * k, py * k); ctx.rotate(angle);
    const g = ctx.createLinearGradient(0, 0, len * k, 0);
    g.addColorStop(0, `rgba(${color},${a})`); g.addColorStop(1, `rgba(${color},0)`);
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, -4 * k); ctx.lineTo(len * k, -spread * k); ctx.lineTo(len * k, spread * k); ctx.lineTo(0, 4 * k); ctx.fill();
    ctx.restore();
  }
  function night(cam, px, d) {
    if (d < 0.01) return;
    ctx.globalCompositeOperation = 'multiply';
    ctx.fillStyle = mix([255, 255, 255], world === 'road' ? [92, 108, 150] : [84, 102, 140], d);
    ctx.beginPath();
    ctx.rect(0, 0, canvas.width, canvas.height);
    if (world === 'road') {                                            // the dark stops at lit windows, so the card game stays clear
      const hx = 6620 - cam;
      ctx.rect((hx + 235) * k, 618 * k, 291 * k, 110 * k);
      for (const i of [0, 2, 3]) ctx.rect((hx + 560 * (i + 0.5) / 5 - 15) * k, 524 * k, 30 * k, 56 * k);
    }
    ctx.fill('evenodd');
    if (world === 'road') {                                            // but the car's roof, passing in front, stays in the dark
      ctx.save();
      ctx.beginPath(); ctx.rect((6855 - cam) * k, 618 * k, 291 * k, 110 * k); ctx.clip();
      ctx.beginPath();
      for (const [cx, cy] of [[90, 288], [132, 238], [160, 222], [190, 214], [270, 208], [334, 216], [366, 240], [386, 288]]) ctx.lineTo((px + (cx - 330) * CAR) * k, (ROAD - 54 * CAR + (cy - 430) * CAR) * k);
      ctx.fill();
      ctx.restore();
    }
    ctx.globalCompositeOperation = 'screen';
    const lamp = '255,206,120', white = '226,234,232';
    if (world === 'road') {
      const wx = 6620 - cam;                                           // the card game, the lit rooms, the street lamps
      glow(wx + 381, 672, 330, lamp, 0.24 * d);
      glow(wx + 381, 772, 260, lamp, 0.4 * d, 0.22);
      for (const l of [6560, 7300]) { glow(l - cam, 632, 150, lamp, 0.7 * d); glow(l - cam, 800, 170, lamp, 0.3 * d, 0.2); }
      shaft(px + 142, 800, 0.05, 420, 52, lamp, 0.55 * d);
      glow(px + 142, 800, 46, lamp, 0.9 * d);
    } else {
      for (let i = 0; i < 34; i++) {                                   // a few windows still lit along the quay
        const wx = 40 + rand(i * 3.3) * 1600 - cam, wy = 420 + rand(i * 7.1) * 130;
        glow(wx, wy, 34, lamp, 0.42 * d);
      }
      const sweep = calm.matches ? 0.5 : 0.62 + Math.sin(t * 0.55) * 0.36;
      const tx = 2820 - cam;                                           // the watchtower's searchlight
      shaft(tx, 352, sweep, 760, 74, white, 0.62 * d); shaft(tx, 352, sweep, 760, 40, white, 0.3 * d);
      glow(tx, 352, 90, white, 0.9 * d);
      const lx = 3940 - cam, turn = calm.matches ? 0 : Math.sin(t * 0.4);   // the harbour light
      shaft(lx, 326, Math.PI + 0.05 * turn, 900, 90, lamp, 0.34 * d * (0.55 + 0.45 * turn)); shaft(lx, 326, -0.05 * turn, 900, 90, lamp, 0.34 * d * (0.55 - 0.45 * turn));
      glow(lx, 326, 120, lamp, 0.85 * d);
      if (ctx.filter !== undefined) for (let i = 0; i < 60; i++) {     // stars
        const sy = rand(i * 4.7) * 330, sx = (rand(i * 9.1) * 2600 - cam * 0.05 + 2600) % 2600;
        ctx.fillStyle = `rgba(255,250,235,${d * (0.35 + 0.35 * Math.sin(t * 1.3 + i))})`;
        ctx.fillRect(sx * k, sy * k, 2.2 * k, 2.2 * k);
      }
    }
    ctx.globalCompositeOperation = 'source-over';
  }

  let grain = null;                                                    // paper tooth over everything
  (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const g = c.getContext('2d'), d = g.createImageData(256, 256);
    for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = Math.random() < 0.6 ? 255 : 30; d.data[i + 3] = Math.random() * 20; }
    g.putImageData(d, 0, 0);
    grain = ctx.createPattern(c, 'repeat');
  })();

  /* --- words over the drawing --- */
  const card = document.querySelector('.place'), intro = document.querySelector('.ride-intro');
  let shown = null, open = true;
  function words(d) {
    const p = curtain > 0.3 ? null : places.find((q) => q.world === world && x >= q.from && x <= q.to) || null;
    if (p !== shown) {
      shown = p;
      card.classList.toggle('is-on', !!p);
      if (p) { card.children[0].textContent = p.name; card.children[1].textContent = p.text; }
    }
    const o = curtain < 0.3 && (world === 'road' ? x < worlds.road.from + 130 : x > worlds.harbor.to - 260);
    if (o !== open) { open = o; intro.classList.toggle('is-away', !o); intro.inert = !o; }
    root.classList.toggle('is-night', d > 0.45 && curtain < 0.5);
  }

  const back = document.querySelector('.go--back'), on = document.querySelector('.go--on'), hint = document.querySelector('.hint');
  function frame(now) {
    const dt = Math.min(0.05, (now - then) / 1000 || 0.016);
    then = now; t += dt;
    const w = worlds[world];
    let goal = want * w.top;
    if (world === 'road' && want < 0) goal *= clamp((x - w.from) / 380);
    if (world === 'harbor' && want > 0) goal *= clamp((w.to - x) / 480);
    const was = v;
    v += (goal - v) * (1 - Math.exp(-dt * (want ? 0.95 : 0.7)));      // slow to gather speed, slower to lose it
    if (Math.abs(v) < 0.5 && !want) v = 0;
    x += v * dt;
    roll += v * dt / (54 * CAR);
    // From one world to the other, through a fade
    if (next === world) {
      if (world === 'road' && x >= w.to) next = 'harbor';
      if (world === 'harbor' && x <= w.from && v < -4) next = 'road';
    }
    if (next !== world) {
      curtain = Math.min(1, curtain + dt / 0.8);
      if (curtain === 1) { world = next; x = world === 'harbor' ? worlds.harbor.from + 20 : worlds.road.to - 60; lead = 0; v = Math.sign(v) * Math.min(Math.abs(v), 220); }
    } else curtain = Math.max(0, curtain - dt / 1.1);
    const here = worlds[world];
    if (world === 'road' && x < here.from) { x = here.from; v *= Math.exp(-dt * 8); }
    if (world === 'harbor' && x > here.to) { x = here.to; v *= Math.exp(-dt * 8); }
    x = clamp(x, here.from - 150, here.to + 150);
    lean += (-clamp((v - was) / dt / here.top, -1, 1) * 0.02 - lean) * (1 - Math.exp(-dt * 3));
    lead += (v / here.top * Math.min(210, view * 0.16) - lead) * (1 - Math.exp(-dt * 0.9));
    const cam = clamp(x - view * (view > 900 ? 0.4 : 0.5) + lead, 0, Math.max(0, here.width - view));
    const px = x - cam, d = dark();

    drawSky(cam);
    if (world === 'road') {
      drawLayer(here.back, cam); drawLayer(here.main, cam);
      drawCar(px); drawBeside(cam);
      drift(cam, 1 - ramp(x, 3000, 3700), 'leaves'); drift(cam, ramp(x, 7500, 8200), 'petals');
      night(cam, px, d);
      drift(cam, ramp(x, 3300, 4000) * (1 - ramp(x, 7200, 7700)), 'snow');
    } else {
      drawWater(); drawLayer(here.back, cam); drawLayer(here.main, cam);
      ripples(cam, 0, BOAT_Y - 4); drawLaunch(px); ripples(cam, BOAT_Y - 4, 2000);
      night(cam, px, d);
    }
    ctx.fillStyle = grain;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    if (curtain > 0) { ctx.fillStyle = `rgba(28,36,54,${ramp(curtain, 0, 1)})`; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    words(d);
    back.disabled = world === 'road' && x <= here.from + 1;
    on.disabled = world === 'harbor' && x >= here.to - 3;
    if ((back.disabled && want < 0) || (on.disabled && want > 0)) want = 0;
    requestAnimationFrame(frame);
  }

  /* --- holding: a side of the picture, a button, or a key --- */
  let gone = false;
  function go(d) {
    want = d;
    root.classList.toggle('is-going', !!d);
    if (d && !gone) { gone = true; setTimeout(() => hint.classList.add('is-gone'), 900); }
  }
  const busy = () => document.querySelector('dialog[open]');
  const side = (e) => (e.clientX < W * 0.4 ? -1 : 1);
  canvas.addEventListener('pointerdown', (e) => { if (e.button) return; try { canvas.setPointerCapture(e.pointerId); } catch { /* fine */ } go(side(e)); });
  canvas.addEventListener('pointermove', (e) => { if (want && e.buttons) go(side(e)); });
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  for (const [b, d] of [[back, -1], [on, 1]]) {
    b.addEventListener('pointerdown', (e) => { if (!e.button) go(d); });
    b.addEventListener('contextmenu', (e) => e.preventDefault());
    b.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); go(d); } });
    b.addEventListener('keyup', () => go(0));
  }
  for (const n of ['pointerup', 'pointercancel', 'blur']) window.addEventListener(n, () => go(0));
  window.addEventListener('keydown', (e) => {
    if (busy() || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'ArrowRight') go(1);
    if (e.key === 'ArrowLeft') go(-1);
  });
  window.addEventListener('keyup', (e) => { if (/^Arrow(Left|Right)$/.test(e.key)) go(0); });
  window.addEventListener('wheel', (e) => {
    if (busy()) return;
    const top = worlds[world].top;
    v = clamp(v + (e.deltaX + e.deltaY) * 0.45, -top, top);
    if (!gone) { gone = true; hint.classList.add('is-gone'); }
  }, { passive: true });

  const at = location.hash.match(/^#at=(harbor:)?(\d+)/);              // for checking a spot: #at=6700, #at=harbor:2500
  if (at) { world = next = at[1] ? 'harbor' : 'road'; x = clamp(+at[2], worlds[world].from, worlds[world].to); }
  const first = [sky, car, wheel];
  Promise.all(first.map((im) => im.decode().catch(() => {}))).then(() => root.classList.add('is-ready'));
  requestAnimationFrame(frame);
})();
