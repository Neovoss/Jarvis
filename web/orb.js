// Jarvis çekirdeği. Orb.setMode('idle'|'listening'|'thinking'|'speaking'|'error')
window.Orb = (() => {
  const canvas = document.getElementById('orb');
  const ctx = canvas.getContext('2d');
  const TAU = Math.PI * 2;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const BOOT_SECONDS = calm ? 0 : 1.9;

  // spin: halka hızı, glow: merkez parlaklığı, wave: dalga yüksekliği, pull: parçacık çekimi
  const MODES = {
    idle:      { spin: 0.35, glow: 0.55, wave: 0.05, pull: 0 },
    listening: { spin: 0.6,  glow: 0.75, wave: 0.15, pull: 0.3 },
    thinking:  { spin: 2.6,  glow: 0.85, wave: 0.08, pull: 1 },
    speaking:  { spin: 0.8,  glow: 0.9,  wave: 0.2,  pull: 0 },
    error:     { spin: 0.1,  glow: 1,    wave: 0.3,  pull: 0 },
  };
  const PALETTES = {
    jarvis: [[85, 214, 242], [108, 140, 255]],
    ultron: [[255, 90, 102], [255, 138, 61]],
    error:  [[255, 60, 80], [255, 60, 80]],
  };
  // r: yarıçap, w: kalınlık, n: parça sayısı, fill: doluluk, v: yön ve hız
  const RINGS = [
    { r: 0.90, w: 1,   n: 1,  fill: 0.82, v: 0.25, color: 0, alpha: 0.5 },
    { r: 0.82, w: 5,   n: 48, fill: 0.35, v: -0.18, color: 0, alpha: 0.4 },
    { r: 0.72, w: 2.5, n: 3,  fill: 0.62, v: 0.7, color: 1, alpha: 0.85 },
    { r: 0.42, w: 4,   n: 4,  fill: 0.55, v: -1.1, color: 0, alpha: 0.8 },
  ];
  const particles = Array.from({ length: 46 }, () => ({
    angle: Math.random() * TAU,
    dist: 0.35 + Math.random() * 0.6,
    speed: 0.1 + Math.random() * 0.35,
    size: 0.6 + Math.random() * 1.3,
    phase: Math.random() * TAU,
  }));

  let mode = 'idle';
  let persona = 'jarvis';
  let targetLevel = 0;
  let level = 0;
  let visible = true;
  let frame = 0;
  let last = 0;
  let time = 0;
  let angle = 0;
  const now = { ...MODES.idle };
  const colors = PALETTES.jarvis.map(c => [...c]);

  const rgba = (i, a) => `rgba(${colors[i].map(Math.round).join(',')},${a})`;
  const easeOut = x => 1 - Math.pow(1 - x, 3);

  function draw(ms){
    frame = requestAnimationFrame(draw);
    const dt = Math.min(0.05, (ms - last) / 1000);
    last = ms;
    time += dt;

    const k = 1 - Math.exp(-dt * 6);
    for(const key in now) now[key] += (MODES[mode][key] - now[key]) * k;
    const palette = PALETTES[mode === 'error' ? 'error' : persona];
    colors.forEach((c, i) => c.forEach((_, j) => { c[j] += (palette[i][j] - c[j]) * k; }));
    if(mode === 'speaking'){
      // Çalan sesin genliği okunamıyor; konuşma ritmi taklit edilir.
      targetLevel = 0.35 + 0.4 * Math.abs(Math.sin(time * 5.1) * Math.sin(time * 2.3 + 1)) + 0.15 * Math.sin(time * 13);
    }
    level += (targetLevel - level) * (1 - Math.exp(-dt * 14));
    angle += dt * now.spin * (calm ? 0.2 : 1);

    const size = Math.round(canvas.clientWidth * devicePixelRatio);
    if(canvas.width !== size) canvas.width = canvas.height = size;
    const R = size / 2;
    const px = R / 140;
    const boot = BOOT_SECONDS ? Math.min(1, time / BOOT_SECONDS) : 1;

    ctx.setTransform(1, 0, 0, 1, R, R);
    ctx.clearRect(-R, -R, size, size);
    ctx.globalCompositeOperation = 'lighter';

    RINGS.forEach((ring, i) => {
      const t = easeOut(Math.max(0, Math.min(1, boot * 1.6 - i * 0.2)));
      if(!t) return;
      const radius = R * ring.r * (2 - t) * (1 + level * 0.025 * (i + 1));
      const start = angle * ring.v + (1 - t) * 5 * Math.sign(ring.v);
      const step = TAU / ring.n;
      ctx.strokeStyle = rgba(ring.color, ring.alpha * t);
      ctx.lineWidth = ring.w * px;
      ctx.beginPath();
      for(let s = 0; s < ring.n; s++){
        const a = start + s * step;
        ctx.moveTo(Math.cos(a) * radius, Math.sin(a) * radius);
        ctx.arc(0, 0, radius, a, a + step * ring.fill * t);
      }
      ctx.stroke();
    });

    // ses dalgası
    const waveIn = easeOut(Math.max(0, boot * 2 - 1));
    for(let layer = 0; layer < 2; layer++){
      const amp = R * (now.wave * 0.25 + level * 0.13) * (layer ? 0.7 : 1);
      ctx.strokeStyle = rgba(layer, (layer ? 0.55 : 0.9) * waveIn);
      ctx.lineWidth = 1.6 * px;
      ctx.beginPath();
      for(let i = 0; i <= 140; i++){
        const a = (i / 140) * TAU;
        const wobble = Math.sin(a * 6 + time * 3.1 + layer * 2) * 0.5
          + Math.sin(a * 11 - time * 4.3) * 0.3
          + Math.sin(a * 17 + time * 6.7 + layer) * 0.2;
        const r = R * 0.57 + wobble * amp;
        ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      ctx.closePath();
      ctx.stroke();
    }

    for(const p of particles){
      p.angle += dt * p.speed * (0.4 + now.spin);
      p.dist -= dt * now.pull * p.speed * 1.2;
      if(p.dist < 0.28) p.dist = 0.95;
      const r = R * p.dist * (1 + (1 - easeOut(boot)) * 0.5);
      const fade = Math.min(1, (0.97 - p.dist) * 8, (p.dist - 0.26) * 8);
      ctx.fillStyle = rgba(0, Math.max(0, fade) * boot * (0.35 + 0.35 * Math.sin(time * 2 + p.phase)));
      ctx.beginPath();
      ctx.arc(Math.cos(p.angle) * r, Math.sin(p.angle) * r, p.size * px, 0, TAU);
      ctx.fill();
    }

    // parlayan merkez
    const breath = 1 + Math.sin(time * 1.7) * 0.06 + level * 0.28;
    const coreR = R * 0.25 * breath * easeOut(boot);
    const halo = ctx.createRadialGradient(0, 0, 0, 0, 0, coreR * 2.6 + 0.01);
    halo.addColorStop(0, rgba(0, 0.75 * now.glow));
    halo.addColorStop(0.35, rgba(0, 0.3 * now.glow));
    halo.addColorStop(1, rgba(1, 0));
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 2.6, 0, TAU);
    ctx.fill();
    const core = ctx.createRadialGradient(0, 0, 0, 0, 0, coreR + 0.01);
    core.addColorStop(0, `rgba(255,255,255,${0.95 * now.glow})`);
    core.addColorStop(0.5, rgba(0, 0.8 * now.glow));
    core.addColorStop(1, rgba(0, 0));
    ctx.fillStyle = core;
    ctx.beginPath();
    ctx.arc(0, 0, coreR, 0, TAU);
    ctx.fill();
  }

  function setVisible(value){
    if(value === visible) return;
    visible = value;
    cancelAnimationFrame(frame);
    if(visible){
      last = performance.now();
      frame = requestAnimationFrame(draw);
    }
  }

  last = performance.now();
  frame = requestAnimationFrame(draw);

  return {
    bootMs: BOOT_SECONDS * 1000,
    calm,
    setMode(value){ mode = value; targetLevel = 0; },
    setLevel(value){ targetLevel = value; },
    setPersona(value){ persona = value; },
    setVisible,
  };
})();
