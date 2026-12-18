'use strict';
const fs = require('node:fs');
const path = require('node:path');

function options(argv) {
  const args = [], flags = {};
  for (const arg of argv) {
    if (!arg.startsWith('--')) { args.push(arg); continue; }
    const i = arg.indexOf('=');
    const key = arg.slice(2, i < 0 ? undefined : i);
    if (!['port', 'timeout', 'full', 'force', 'json'].includes(key)) throw new Error(`Unknown option: --${key}`);
    if (['full', 'force', 'json'].includes(key) && i >= 0) throw new Error(`--${key} is a switch; omit it for false.`);
    if (['port', 'timeout'].includes(key) && (i < 0 || !arg.slice(i + 1))) throw new Error(`--${key} requires a value.`);
    flags[key] = i < 0 ? true : arg.slice(i + 1);
  }
  const port = Number(flags.port ?? 9222), timeout = Number(flags.timeout ?? 15000);
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Port must be 1..65535.');
  if (!Number.isInteger(timeout) || timeout < 100 || timeout > 120000) throw new Error('Timeout must be 100..120000 milliseconds.');
  return { args, flags, port, timeout };
}

function client({ port = 9222, timeout = 15000 } = {}) {
  const base = `http://127.0.0.1:${port}`;
  async function http(endpoint, method = 'GET') {
    const response = await fetch(base + endpoint, { method, redirect: 'error', signal: AbortSignal.timeout(timeout) });
    if (!response.ok) throw new Error(`CDP HTTP ${response.status} for ${endpoint.split('?')[0]}`);
    return response;
  }
  async function tabs() { return (await (await http('/json/list')).json()).filter(t => t.type === 'page'); }
  async function findTab(selector) {
    if (!selector || selector === 'first') throw new Error('Specify a tab ID, URL, or unique title. Use tabs first.');
    const all = await tabs();
    const exact = all.filter(t => t.id === selector || t.url === selector);
    const matches = exact.length ? exact : all.filter(t => t.url.includes(selector) || (t.title || '').includes(selector));
    if (matches.length !== 1) throw new Error(matches.length ? `Ambiguous tab: ${matches.length} matches; use an exact tab ID.` : 'No tab matches; use tabs to inspect available IDs.');
    return matches[0];
  }
  function request(tab, method, params = {}) {
    return new Promise((resolve, reject) => {
      let finished = false, ws;
      const timer = setTimeout(() => finish(new Error(`CDP timeout: ${method}`)), timeout);
      function finish(error, value) {
        if (finished) return;
        finished = true; clearTimeout(timer);
        if (ws && ws.readyState < 2) ws.close();
        error ? reject(error) : resolve(value);
      }
      try {
        const address = new URL(tab.webSocketDebuggerUrl);
        if (!['ws:', 'wss:'].includes(address.protocol) || !['localhost', '127.0.0.1', '[::1]'].includes(address.hostname) || Number(address.port) !== Number(port)) throw new Error('Refusing nonlocal CDP WebSocket endpoint.');
        ws = new WebSocket(address);
        ws.addEventListener('message', event => {
          try {
            const message = JSON.parse(event.data);
            if (message.id !== 1) return;
            finish(message.error ? new Error(message.error.message) : null, message.result);
          } catch (error) { finish(error); }
        });
        ws.addEventListener('error', () => finish(new Error('CDP WebSocket connection failed.')));
        ws.addEventListener('close', () => finish(new Error(`CDP connection closed before ${method} completed.`)));
        ws.addEventListener('open', () => {
          try { ws.send(JSON.stringify({ id: 1, method, params })); } catch (error) { finish(error); }
        });
      } catch (error) { finish(error); }
    });
  }
  async function evaluate(tab, expression) {
    const result = await request(tab, 'Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) throw new Error(`Page JS exception: ${result.exceptionDetails.exception?.description || result.exceptionDetails.text}`);
    return result.result?.value;
  }
  async function screenshot(tab, output, full = false) {
    const params = { format: 'png', captureBeyondViewport: full };
    if (full) {
      const layout = await request(tab, 'Page.getLayoutMetrics');
      const size = layout.cssContentSize || layout.contentSize;
      params.clip = { x: 0, y: 0, width: Math.ceil(size.width), height: Math.ceil(size.height), scale: 1 };
    }
    const result = await request(tab, 'Page.captureScreenshot', params);
    const resolved = path.resolve(output);
    fs.mkdirSync(path.dirname(resolved), { recursive: true });
    fs.writeFileSync(resolved, Buffer.from(result.data, 'base64'), { flag: 'wx' });
    return resolved;
  }
  return { http, tabs, findTab, request, evaluate, screenshot };
}
function webURL(value) {
  const url = new URL(value);
  if (!['http:', 'https:', 'about:'].includes(url.protocol) || (url.protocol === 'about:' && url.href !== 'about:blank')) throw new Error('Use an HTTP(S) URL or about:blank.');
  if (url.username || url.password) throw new Error('Do not put credentials in URLs.');
  return url.href;
}
module.exports = { options, client, webURL };
