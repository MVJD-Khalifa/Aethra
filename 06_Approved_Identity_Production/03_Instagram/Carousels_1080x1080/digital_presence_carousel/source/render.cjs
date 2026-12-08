/* Render all 5 V2 square (1080x1080) AETHRA carousel SVGs with embedded fonts in Chromium, verify bounds, and assemble a 5-slide V2 contact sheet. */
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { chromium } = require('C:/Users/MVJD/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const dir = path.resolve(__dirname, '..');
const sourceDir = path.join(dir, 'source');
const exportsDir = path.join(dir, 'exports_v2');
const qaDir = path.join(dir, 'qa');

fs.mkdirSync(exportsDir, { recursive: true });
fs.mkdirSync(qaDir, { recursive: true });

const svgFiles = fs.readdirSync(sourceDir).filter(f => /^slide_\d\d_.*\.svg$/.test(f)).sort();

(async () => {
  assert.strictEqual(svgFiles.length, 5, 'Expected 5 slide SVGs');
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  });

  const report = {
    version: 'v2',
    canvas: [1080, 1080],
    renderer: 'Chrome / Playwright; deviceScaleFactor=1; embedded local fonts; network blocked',
    slides: []
  };

  try {
    const page = await browser.newPage({
      viewport: { width: 1080, height: 1080 },
      deviceScaleFactor: 1
    });
    await page.route('**/*', r => r.abort());

    const renderedPngs = [];

    for (const file of svgFiles) {
      const name = file.replace(/\.svg$/, '');
      const svg = fs.readFileSync(path.join(sourceDir, file), 'utf8');
      await page.setContent(
        '<html lang="ar"><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;width:1080px;height:1080px;overflow:hidden;background:#FCFBFF}svg{display:block}</style></head><body>' +
        svg +
        '</body></html>'
      );

      await page.evaluate(async () => {
        await Promise.all([...document.fonts].map(font => font.load()));
        await document.fonts.ready;
        await Promise.all(
          [...document.querySelectorAll('image')].map(
            im =>
              new Promise((resolve, reject) => {
                const i = new Image();
                i.onload = resolve;
                i.onerror = reject;
                i.src = im.getAttribute('href');
              })
          )
        );
      });

      const check = await page.evaluate(() => {
        const svgEl = document.querySelector('svg');
        const texts = [...svgEl.querySelectorAll('text')].map(t => {
          const b = t.getBBox();
          const z = t.dataset.zone ? t.dataset.zone.split(',').map(Number) : [48, 48, 1032, 1032];
          return {
            key: t.dataset.copyKey || null,
            text: t.textContent,
            font: t.getAttribute('font-family'),
            size: Number(t.getAttribute('font-size')),
            direction: t.getAttribute('direction'),
            box: [Number(b.x.toFixed(2)), Number(b.y.toFixed(2)), Number(b.width.toFixed(2)), Number(b.height.toFixed(2))],
            zone: z,
            fits: b.x >= z[0] - 1 && b.y >= z[1] - 1 && b.x + b.width <= z[2] + 1 && b.y + b.height <= z[3] + 1
          };
        });
        return {
          canvas: [svgEl.width.baseVal.value, svgEl.height.baseVal.value],
          viewBox: svgEl.getAttribute('viewBox'),
          fonts: [...document.fonts].map(f => ({ family: f.family, weight: f.weight, status: f.status })),
          texts
        };
      });

      assert.deepStrictEqual(check.canvas, [1080, 1080]);
      const requiredFamilies = ['IBM Plex Sans Arabic', 'IBM Plex Mono', 'Space Grotesk'];
      const loadedCheck = check.fonts.filter(f => requiredFamilies.includes(f.family));
      assert(loadedCheck.length > 0 && loadedCheck.every(f => f.status === 'loaded'), `Font load failed on ${file}`);

      const failures = check.texts.filter(t => !t.fits);
      const outPng = `${name}_v2_1080x1080.png`;
      const outPath = path.join(exportsDir, outPng);
      await page.locator('svg').screenshot({ path: outPath, type: 'png' });
      renderedPngs.push({ name, outPng, outPath });

      report.slides.push({
        file: outPng,
        svg: file,
        canvas: check.canvas,
        text_count: check.texts.length,
        text_bounds_failures: failures,
        texts: check.texts
      });

      console.log(outPng, 'failures:', failures.length);
      if (failures.length) {
        console.error(JSON.stringify(failures, null, 2));
      }
    }

    // Build 5-slide V2 contact sheet preview (3x2 grid on #F2EDFF canvas) directly from actual final V2 1080x1080 PNGs
    const thumbW = 520;
    const thumbH = 520;
    const gap = 36;
    const headerH = 110;
    const labelH = 38;
    const sheetW = 3 * thumbW + 4 * gap;
    const sheetH = headerH + 2 * thumbH + 3 * gap + 2 * labelH;

    const cardsHtml = renderedPngs.map((item, idx) => {
      const b64 = fs.readFileSync(item.outPath).toString('base64');
      const col = idx < 3 ? idx : (idx - 3);
      const row = idx < 3 ? 0 : 1;
      const offsetX = idx < 3 ? 0 : Math.floor((thumbW + gap) / 2);
      const x = gap + offsetX + col * (thumbW + gap);
      const y = headerH + gap + row * (thumbH + gap + labelH);
      return `
        <div style="position:absolute;left:${x}px;top:${y}px;width:${thumbW}px;">
          <img src="data:image/png;base64,${b64}" style="width:${thumbW}px;height:${thumbH}px;border-radius:14px;display:block;box-shadow:0 8px 28px rgba(23,19,39,0.08);border:1.5px solid #E2D9FA;" />
          <div style="margin-top:10px;font-family:'IBM Plex Mono',monospace;font-size:15px;color:#615B73;display:flex;justify-content:space-between;">
            <span>0${idx + 1} / 05</span>
            <span>${item.outPng}</span>
          </div>
        </div>
      `;
    }).join('\n');

    const fontMonoB64 = fs.readFileSync(path.join(dir, 'assets/fonts/IBMPlexMono-500.ttf')).toString('base64');
    const fontGroteskB64 = fs.readFileSync(path.join(dir, 'assets/fonts/SpaceGrotesk-600.ttf')).toString('base64');

    await page.setViewportSize({ width: sheetW, height: sheetH });
    await page.setContent(`
      <html><head><meta charset="utf-8"><style>
        @font-face{font-family:'Space Grotesk';font-weight:600;src:url(data:font/ttf;base64,${fontGroteskB64}) format('truetype');}
        @font-face{font-family:'IBM Plex Mono';font-weight:500;src:url(data:font/ttf;base64,${fontMonoB64}) format('truetype');}
        html,body{margin:0;padding:0;width:${sheetW}px;height:${sheetH}px;background:#F2EDFF;position:relative;overflow:hidden;}
      </style></head><body>
        <div style="padding:32px 36px 0 36px;display:flex;justify-content:space-between;align-items:baseline;">
          <div>
            <div style="font-family:'Space Grotesk',sans-serif;font-size:32px;font-weight:600;color:#171327;">AETHRA — Digital Presence Carousel V2 (5 Slides)</div>
            <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;color:#5D2BE7;margin-top:6px;">1080 × 1080 SQUARE · REFINED V2 · APPROVED BRAND SYSTEM</div>
          </div>
          <div style="font-family:'IBM Plex Mono',monospace;font-size:14px;color:#615B73;">FROM THE UNSEEN TO THE EXTRAORDINARY</div>
        </div>
        ${cardsHtml}
      </body></html>
    `);
    await page.evaluate(async () => {
      await Promise.all([...document.fonts].map(font => font.load()));
      await document.fonts.ready;
    });
    const contactPath = path.join(dir, 'contact_sheet_v2.png');
    await page.screenshot({ path: contactPath, type: 'png' });
    console.log('Saved V2 contact sheet:', contactPath);

    fs.writeFileSync(path.join(qaDir, 'render_validation_v2.json'), JSON.stringify(report, null, 2));
    const totalFailures = report.slides.reduce((acc, s) => acc + s.text_bounds_failures.length, 0);
    if (totalFailures > 0) process.exitCode = 2;
  } finally {
    await browser.close();
  }
})();
