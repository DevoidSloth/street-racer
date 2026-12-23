// Films planned shots from the real game, one frame at a time, so the result is smooth however heavy the scene.
//   python3 tools/gpu.py node tools/film.mjs <plan.json> <outDir> [port] [only-shot-name,...]
// plan: { fps, w, h, takes: [{ map, car, look?, mode: 'free'|'race', start?: {x,z,h}, skill?, wait?, seconds, shots: [{ name, type, t0, len, rate?, blur?, ... }] }] }
// Shot types and parameters: src/director.js (eval). Shot type 'still' uses { p, l, move: [dx,dy,dz], fov } for places without cars.
import { chromium } from 'playwright'; import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [planF, out, port = '5181', only] = process.argv.slice(2), plan = JSON.parse(fs.readFileSync(planF)), { fps = 60, w = 1920, h = 1080 } = plan, want = only?.split(','); fs.mkdirSync(out, { recursive: true });
const exe = os.homedir()+'/Library/Caches/ms-playwright/chromium-1243/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const b = await chromium.launch({ executablePath: exe, headless: false, args: ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows'] });
for (const [ti, k] of plan.takes.entries()) {
  const shots = k.shots.filter(s => !want || want.includes(s.name)); if (!shots.length) continue; const t0 = Date.now();
  const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 }); p.on('pageerror', e => console.log('page error', e.message)); let ff;
  await p.addInitScript(() => { let s = 1234567; Math.random = () => { s |= 0; s = s+0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t+Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0)/4294967296; }; });
  await p.exposeFunction('__frame', s => new Promise(r => ff.stdin.write(Buffer.from(s, 'base64'), r)));
  await p.goto(`http://localhost:${port}/?map=${k.map}&play=free`); await p.waitForFunction(() => window.G?.S.ready, null, { timeout: 60000 });
  // record the take at a fixed step, without drawing it
  const len = await p.evaluate(async k => { const { G } = window; G.settings.quality = 'ultra'; await G.setCar(k.car); if (k.look) G.view.setLook(Object.assign(G.S.looks[k.car] ??= {}, k.look)); await G.start(k.mode ?? 'free'); G.renderer.setAnimationLoop(null); G.dir.I = null; G.S.frozen = false; G.S.go = 0; G.S.state = 'play'; if (k.start) G.spawn(k.start);
    const all = [G.S.me, ...G.S.ai.map(a => a.v)], D = new G.Driver(G.S.me, G.data.circuit, k.skill ?? .9, k.seed ?? 3), dt = 1/120; G.rec.cap = Math.max(G.rec.cap, (k.seconds+2)*60); G.rec.clear();
    const n = (k.seconds+(k.wait ?? 0))*120; for (let i = 0; i < n; i++) { G.S.me.step(dt, D.think(dt, all)); for (const a of G.S.ai) a.v.step(dt, a.drv.think(dt, all)); if (all.length > 1) G.resolveCars(all); if ((i & 1) && i > (k.wait ?? 0)*120) G.rec.push(all, 1/60); for (const v of all) v.events.length = 0; } return G.rec.length; }, k);
  fs.writeFileSync(path.join(out, `take${ti}.json`), JSON.stringify(await p.evaluate(() => { const o = {}, r = []; for (let t = 0; t < G.rec.length; t += 1/30) { G.rec.sample(0, t, o); r.push({ time: +t.toFixed(3), x: +o.x.toFixed(2), y: +o.y.toFixed(2), z: +o.z.toFixed(2), h: +o.h.toFixed(3), rpm: Math.round(o.rpm), throttle: +o.throttle.toFixed(2), speed: +o.speed.toFixed(2), drift: +o.drift.toFixed(2), slip: +Math.max(...o.wheels.map(w => w.skid)).toFixed(2) }); } return r; })));
  // a shot can ask for the n-th biggest slide of the take instead of a time: { peak: 0, off: -.6 }
  const tr = JSON.parse(fs.readFileSync(path.join(out, `take${ti}.json`))), pk = []; for (const q of [...tr].sort((a, b) => b.drift*Math.min(b.speed, 24)-a.drift*Math.min(a.speed, 24))) { if (pk.length > 5) break; if (q.time > 2.4 && q.time < k.seconds-3 && pk.every(z => Math.abs(z-q.time) > 2.6)) pk.push(q.time); } console.log('slides at', pk.join(' '));
  for (const s of shots) if (s.ramp) s.rate = (s.ramp[0]*(s.ramp[2]+.11)+s.ramp[1]*(.89-s.ramp[2])); for (const s of shots) if (s.peak != null) s.t0 = Math.max(1.3, (pk[s.peak] ?? pk[0])+(s.off ?? 0));
  for (const s of shots) fs.writeFileSync(path.join(out, s.name+'.json'), JSON.stringify({ take: ti, car: k.car, map: k.map, t0: s.t0, rate: s.rate ?? 1, ramp: s.ramp, len: s.len }));   // for the sound edit
  for (const s of shots) {
    ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-pix_fmt', 'yuv420p', path.join(out, s.name+'.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    const lim = setTimeout(() => { console.log('STUCK', s.name); b.close().finally(() => process.exit(1)); }, (60+s.len*fps*.8)*1000), w0 = Date.now();
    await p.evaluate(async ({ s, fps }) => { const { G } = window, cv = G.renderer.domElement, S = G.S; document.getElementById('ui').style.display = 'none'; S.fixed = true; const pre = 1.2, send = () => window.__frame(cv.toDataURL('image/jpeg', .97).slice(23)), gl = G.renderer.getContext(), px = new Uint8Array(4), mc = new MessageChannel(), rest = () => { gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return new Promise(r => { mc.port1.onmessage = r; mc.port2.postMessage(0); }); }; /* timers are throttled in background pages, messages are not */
      const still = s.type === 'still', t0 = s.t0 ?? 0; G.dir.stop(); G.dir.start(G.world, 0, G.rec.length); S.state = 'replay'; G.pipe.film(1); G.pipe.grade.aperture.value = s.blur ?? .12;
      const go = still ? null : { ...s, t0: Math.max(0, t0-pre), len: s.len*(s.rate ?? 1)+pre, rate: 1 }; const real = still ? null : { ...s, len: s.len*(s.rate ?? 1)*(s.ramp ? 1.15 : 1.02) };
      if (still) { G.dir.force({ type: 'still', t0, len: 999, rate: s.rate ?? 1, p: s.p, l: s.l, move: s.move ?? [0, 0, 0], secs: s.len, fov: s.fov }); for (let i = 0; i < 20; i++) { G.frame(); await rest(); } }
      else { G.dir.force(go); G.dir.shot.t0 = t0; G.dir.shot.t1 = t0+real.len; while (G.dir.t < t0-1/60) { G.frame(); await rest(); } G.dir.fixedRate = s.rate ?? 1; }
      const n = Math.round(s.len*fps); for (let i = 0; i < n; i++) { if (s.ramp) { const u = Math.min(1, Math.max(0, (i/n-(s.ramp[2] ?? .35))/.22)), e = u*u*(3-2*u); G.dir.fixedRate = s.ramp[0]+(s.ramp[1]-s.ramp[0])*e; } G.frame(); await send(); } }, { s, fps });
    clearTimeout(lim); ff.stdin.end(); await new Promise(r => ff.on('close', r)); console.log(s.name, s.len+'s', 'took', ((Date.now()-w0)/1000).toFixed(1)+'s');
  }
  await p.close(); console.log(`take ${ti} ${k.map}/${k.car}: recorded ${len.toFixed(1)}s, ${((Date.now()-t0)/1000).toFixed(0)}s wall`);
}
await b.close();
