const fs = require('fs');
const path = require('path');
const net = require('net');
const os = require('os');
const { spawn } = require('child_process');
const { pathToFileURL } = require('url');

const assetsDir = __dirname;
const htmlPath = path.resolve(assetsDir, '..', 'database_er_diagrams.html');
const manifest = JSON.parse(fs.readFileSync(path.join(assetsDir, 'database_er_manifest.json'), 'utf8'));
const requestedId = process.argv[2];
const selectedFigures = requestedId
  ? manifest.figures.filter(figure => figure.id === requestedId)
  : manifest.figures;
if (selectedFigures.length === 0) {
  throw new Error(`未找到指定图：${requestedId}`);
}
const browserCandidates = [
  process.env.CHROME_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
].filter(Boolean);
const browserPath = browserCandidates.find(candidate => fs.existsSync(candidate));

if (!browserPath) {
  throw new Error('未找到 Microsoft Edge 或 Google Chrome。');
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

async function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port;
      server.close(() => resolve(port));
    });
  });
}

async function waitForBrowser(port) {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (response.ok) return response.json();
    } catch (_) {
      // 浏览器仍在启动。
    }
    await sleep(100);
  }
  throw new Error('浏览器调试端口启动超时。');
}

function connect(webSocketUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(webSocketUrl);
    const pending = new Map();
    let nextId = 0;
    ws.addEventListener('open', () => {
      resolve({
        send(method, params = {}) {
          return new Promise((resolveSend, rejectSend) => {
            const id = ++nextId;
            pending.set(id, { resolve: resolveSend, reject: rejectSend });
            ws.send(JSON.stringify({ id, method, params }));
          });
        },
        close() {
          ws.close();
        }
      });
    });
    ws.addEventListener('message', event => {
      const message = JSON.parse(event.data);
      if (!message.id || !pending.has(message.id)) return;
      const handlers = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) {
        handlers.reject(new Error(`${message.error.message || 'CDP error'} ${message.error.data || ''}`));
      } else {
        handlers.resolve(message.result || {});
      }
    });
    ws.addEventListener('error', reject);
  });
}

function pngSize(buffer) {
  return {
    width: buffer.readUInt32BE(16),
    height: buffer.readUInt32BE(20)
  };
}

(async () => {
  const port = await freePort();
  const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'database-er-export-'));
  const browser = spawn(browserPath, [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--remote-allow-origins=*',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
    'about:blank'
  ], { stdio: 'ignore' });

  let cdp;
  try {
    const targets = await waitForBrowser(port);
    const page = targets.find(target => target.type === 'page');
    if (!page) throw new Error('未找到浏览器页面目标。');
    cdp = await connect(page.webSocketDebuggerUrl);
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');

    const htmlUrl = pathToFileURL(htmlPath).href;
    const results = [];
    for (const figure of selectedFigures) {
      await cdp.send('Emulation.setDeviceMetricsOverride', {
        width: 1800,
        height: 1200,
        deviceScaleFactor: 1,
        mobile: false
      });
      await cdp.send('Page.navigate', { url: `${htmlUrl}?figure=${encodeURIComponent(figure.id)}` });

      let status = {};
      for (let attempt = 0; attempt < 300; attempt += 1) {
        const evaluation = await cdp.send('Runtime.evaluate', {
          expression: `JSON.stringify({ready: !!window.__diagramsReady, error: window.__diagramsError || null, svg: document.querySelectorAll('[data-export-target] svg').length})`,
          returnByValue: true
        });
        status = JSON.parse(evaluation.result.value || '{}');
        if (status.error || (status.ready && status.svg > 0)) break;
        await sleep(100);
      }
      if (status.error) throw new Error(`${figure.id}: ${status.error}`);
      if (!status.ready || !status.svg) throw new Error(`${figure.id}: Mermaid 渲染超时。`);
      await sleep(150);

      const rectResult = await cdp.send('Runtime.evaluate', {
        expression: `(() => {
          const figure = document.querySelector('[data-export-target]');
          const rect = figure.getBoundingClientRect();
          return {
            x: Math.max(0, rect.left + window.scrollX),
            y: Math.max(0, rect.top + window.scrollY),
            width: Math.ceil(rect.width),
            height: Math.ceil(rect.height)
          };
        })()`,
        returnByValue: true
      });
      const rect = rectResult.result.value;
      if (!rect || rect.width < 100 || rect.height < 100) {
        throw new Error(`${figure.id}: 图片区域异常 ${JSON.stringify(rect)}`);
      }

      await cdp.send('Emulation.setDeviceMetricsOverride', {
        width: rect.width,
        height: rect.height,
        deviceScaleFactor: 1.5,
        mobile: false
      });
      await sleep(80);
      const screenshot = await cdp.send('Page.captureScreenshot', {
        format: 'png',
        fromSurface: true,
        captureBeyondViewport: true,
        clip: { x: 0, y: 0, width: rect.width, height: rect.height, scale: 1 }
      });
      const buffer = Buffer.from(screenshot.data, 'base64');
      const dimensions = pngSize(buffer);
      if (dimensions.width < rect.width || dimensions.height < rect.height) {
        throw new Error(`${figure.id}: PNG 尺寸不完整 ${JSON.stringify(dimensions)}`);
      }
      fs.writeFileSync(path.join(assetsDir, figure.png), buffer);
      results.push({ id: figure.id, ...dimensions, bytes: buffer.length });
      console.log(`${figure.id}: ${dimensions.width}x${dimensions.height}, ${buffer.length} bytes`);
    }

    if (!requestedId) {
      await cdp.send('Page.navigate', { url: htmlUrl });
      let previewStatus = {};
      for (let attempt = 0; attempt < 300; attempt += 1) {
        const evaluation = await cdp.send('Runtime.evaluate', {
          expression: `JSON.stringify({ready: !!window.__diagramsReady, error: window.__diagramsError || null, mermaidSvg: document.querySelectorAll('.mermaid svg').length, overviewSvg: document.querySelectorAll('.overview_svg').length})`,
          returnByValue: true
        });
        previewStatus = JSON.parse(evaluation.result.value || '{}');
        if (previewStatus.error || previewStatus.ready) break;
        await sleep(100);
      }
      if (previewStatus.error) throw new Error(`HTML 预览：${previewStatus.error}`);
      if (!previewStatus.ready || previewStatus.mermaidSvg !== 12 || previewStatus.overviewSvg !== 1) {
        throw new Error(`HTML 预览渲染不完整：${JSON.stringify(previewStatus)}`);
      }
      console.log(`HTML_PREVIEW_OK mermaid=${previewStatus.mermaidSvg} overview=${previewStatus.overviewSvg}`);
    }

    await cdp.send('Browser.close');
    cdp.close();
    console.log(`EXPORT_OK figures=${results.length}`);
  } catch (error) {
    if (cdp) {
      try {
        await cdp.send('Browser.close');
        cdp.close();
      } catch (_) {
        // 保留原始错误。
      }
    }
    throw error;
  }
})().catch(error => {
  console.error(error.stack || error.message || error);
  process.exitCode = 1;
});
