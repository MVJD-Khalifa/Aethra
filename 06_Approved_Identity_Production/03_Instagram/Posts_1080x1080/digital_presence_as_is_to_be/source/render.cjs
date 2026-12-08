/* Render the self-contained 1080x1080 AETHRA SVG with embedded Arabic & Latin fonts in Chromium. */
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { chromium } = require('C:/Users/MVJD/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const dir = path.resolve(__dirname, '..');
const sourceDir = path.join(dir, 'source');
const exportsDir = path.join(dir, 'exports');
const qaDir = path.join(dir, 'qa');

fs.mkdirSync(exportsDir, { recursive: true });
fs.mkdirSync(qaDir, { recursive: true });

const svgFile = 'aethra_digital_presence_as_is_to_be.svg';
const outPng = 'aethra_digital_presence_as_is_to_be_1080x1080.png';

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1080, height: 1080 },
      deviceScaleFactor: 1
    });
    await page.route('**/*', r => r.abort());

    const svg = fs.readFileSync(path.join(sourceDir, svgFile), 'utf8');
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
    assert(loadedCheck.length > 0 && loadedCheck.every(f => f.status === 'loaded'), 'Required fonts failed to load');

    const failures = check.texts.filter(t => !t.fits);
    await page.locator('svg').screenshot({ path: path.join(exportsDir, outPng), type: 'png' });

    // Also render a 360x360 feed-preview downscale check to verify mobile legibility
    await page.setViewportSize({ width: 360, height: 360 });
    await page.setContent(
      '<html><head><style>html,body{margin:0;padding:0;width:360px;height:360px;overflow:hidden}img{width:360px;height:360px;display:block}</style></head><body><img src="data:image/png;base64,' +
      fs.readFileSync(path.join(exportsDir, outPng)).toString('base64') +
      '"/></body></html>'
    );
    await page.screenshot({ path: path.join(qaDir, 'preview_360x360.png'), type: 'png' });

    fs.writeFileSync(path.join(qaDir, 'render_validation.json'), JSON.stringify({ ...check, text_bounds_failures: failures }, null, 2));
    console.log('Rendered:', outPng, 'Failures:', failures.length);
    if (failures.length) {
      console.error(JSON.stringify(failures, null, 2));
      process.exitCode = 2;
    }
  } finally {
    await browser.close();
  }
})();
