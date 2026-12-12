// Usage:
//   node render.js stills <outdir> <t1> <t2> ...     -> PNG frames at given seconds
//   node render.js video <out.mp4> <audio.mp3> [fps] -> full video with audio
// Prefix with VERTICAL=1 for the 9:16 Shorts layout.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const [mode, target, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch();
  const vertical = !!process.env.VERTICAL;   // VERTICAL=1 -> 1080x1920 Shorts layout
  const page = await browser.newPage({ viewport: vertical ? { width: 1080, height: 1920 } : { width: 1920, height: 1080 } });
  await page.goto('file://' + path.resolve(__dirname, 'scene.html') + (vertical ? '?v=1' : ''));
  await page.evaluate(async () => {
    await Promise.all(['400', '700', '800', '900'].map(w => document.fonts.load(`${w} 40px Cairo`, 'عربي 2017')));
    await document.fonts.ready;
  });
  const stage = await page.$('#stage');

  if (mode === 'stills') {
    for (const tt of rest) {
      await page.evaluate(t => window.render(t), +tt);
      await stage.screenshot({ path: path.join(target, `still_${tt}.png`) });
      console.log('still', tt);
    }
  } else {
    const [audio, fpsArg] = rest;
    const fps = +(fpsArg || 30);
    const dur = await page.evaluate(() => window.DUR);
    const n = Math.round(dur * fps);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-i', audio, '-af', 'apad', '-shortest', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
      '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', target], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => window.render(t), i / fps);
      const buf = await stage.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 90 === 0) console.log(`frame ${i}/${n}`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
