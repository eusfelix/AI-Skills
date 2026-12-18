#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { execFileSync, spawn } = require('node:child_process');
const { options, client, webURL } = require('./cdp');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const print = value => { if (value !== undefined) console.log(typeof value === 'string' ? value : JSON.stringify(value, null, 2)); };
function running() {
  if (process.platform !== 'win32') return false;
  try { return /brave\.exe/i.test(execFileSync('tasklist.exe', ['/FI', 'IMAGENAME eq brave.exe', '/NH'], { encoding: 'utf8', windowsHide: true, timeout: 5000 })); } catch { return false; }
}
function executable() {
  const candidates = [process.env.BRAVE_PATH, ...[process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean).map(root => path.join(root, 'BraveSoftware/Brave-Browser/Application/brave.exe'))];
  const found = candidates.find(p => p && fs.existsSync(p));
  if (!found) throw new Error('brave.exe not found. Set BRAVE_PATH.');
  return found;
}
async function main(argv = process.argv.slice(2)) {
  const opts = options(argv), api = client(opts), [command, selector, value] = opts.args;
  if (!command || command === 'help') { print('brave.js status | start [--force] | tabs [--json] | open URL | nav TAB URL | eval TAB EXPR_OR_@FILE | close TAB | screenshot TAB [PATH] [--full]\nOptions: --port=9222 --timeout=15000. TAB must identify exactly one tab.'); return; }
  if (command === 'status') {
    let version;
    try { version = await (await api.http('/json/version')).json(); } catch { /* unavailable */ }
    print({ braveRunning: running(), debugPortOpen: !!version, port: opts.port, browser: version?.Browser || null, ready: !!version }); return;
  }
  if (command === 'start') {
    if (process.platform !== 'win32') throw new Error('Browser launch helper supports Windows only.');
    try { await api.http('/json/version'); print('Debug endpoint already available. Check status and tabs before use.'); return; } catch { /* launch below */ }
    const exe = executable();
    if (running()) {
      if (!opts.flags.force) throw new Error('Brave is running without CDP. Obtain approval to restart, then use start --force.');
      execFileSync('taskkill.exe', ['/IM', 'brave.exe'], { windowsHide: true, timeout: 10000, stdio: 'ignore' });
      const deadline = Date.now() + 8000;
      while (running() && Date.now() < deadline) await delay(400);
      if (running()) throw new Error('Brave did not close. Ask the user to close it after saving; forced termination was not attempted.');
    }
    const child = spawn(exe, [`--remote-debugging-port=${opts.port}`, '--remote-debugging-address=127.0.0.1', '--restore-last-session'], { detached: true, stdio: 'ignore', windowsHide: true });
    await new Promise((resolve, reject) => { child.once('spawn', resolve); child.once('error', reject); });
    child.unref();
    const deadline = Date.now() + 25000;
    const probe = client({ port: opts.port, timeout: 1000 });
    while (Date.now() < deadline) { try { await probe.http('/json/version'); print(`Brave CDP ready on ${opts.port}.`); return; } catch { await delay(400); } }
    throw new Error('Brave launched but CDP did not open. Browser policy/profile restrictions may require a dedicated debug profile; do not move the user profile.');
  }
  if (command === 'tabs') { const all = await api.tabs(); print(opts.flags.json ? all.map(({ id, title, url }) => ({ id, title, url })) : all.map(t => `[${t.id}] ${t.title} | ${t.url}`).join('\n') || 'no tabs'); return; }
  if (command === 'open') {
    if (!selector) throw new Error('Usage: open URL');
    const tab = await (await api.http(`/json/new?${encodeURIComponent(webURL(selector))}`, 'PUT')).json();
    print({ id: tab.id, url: tab.url, state: 'opened; inspect readiness before interacting' }); return;
  }
  if (!['nav', 'eval', 'close', 'screenshot'].includes(command)) throw new Error(`Unknown command: ${command}`);
  const tab = await api.findTab(selector);
  if (command === 'eval') {
    if (!value) throw new Error('Usage: eval TAB EXPR_OR_@FILE');
    let expression = value;
    if (value.startsWith('@')) {
      const filename = value.slice(1);
      const info = fs.statSync(filename);
      if (!info.isFile() || info.size > 1048576) throw new Error('Expected an explicit script file of at most 1 MiB.');
      expression = fs.readFileSync(filename, 'utf8');
    }
    print(await api.evaluate(tab, expression)); return;
  }
  if (command === 'close') { await api.http(`/json/close/${encodeURIComponent(tab.id)}`); print(`closed ${tab.id}`); return; }
  if (command === 'screenshot') { print(await api.screenshot(tab, value || path.join(os.tmpdir(), 'opencode', `shot-${Date.now()}.png`), !!opts.flags.full)); return; }
  if (!value) throw new Error('Usage: nav TAB URL');
  const result = await api.request(tab, 'Page.navigate', { url: webURL(value) });
  if (result.errorText) throw new Error(`Navigation failed: ${result.errorText}`);
  const deadline = Date.now() + opts.timeout;
  while (Date.now() < deadline) {
    await delay(250);
    try {
      const state = await api.evaluate(tab, '({url:location.href,ready:document.readyState})');
      if (state.ready === 'complete') {
        const tree = await api.request(tab, 'Page.getFrameTree');
        if (result.loaderId && tree.frameTree.frame.loaderId !== result.loaderId) continue;
        print({ id: tab.id, ...state }); return;
      }
    } catch (error) { if (!/context|navigat/i.test(error.message)) throw error; }
  }
  throw new Error('Navigation readiness timed out; inspect the tab before continuing.');
}
if (require.main === module) main().catch(error => { console.error('ERR:', error.message); process.exitCode = 1; });
module.exports = { main };
