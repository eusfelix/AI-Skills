#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const net = require('node:net');
const tls = require('node:tls');
function encode(word) {
  const data = Buffer.from(word, 'utf8'), n = data.length;
  if (n > 16 * 1024 * 1024) throw new Error('API word exceeds local size limit.');
  const head = n < 0x80 ? [n] : n < 0x4000 ? [(n >> 8) | 0x80, n & 255] : n < 0x200000 ? [(n >> 16) | 0xc0, (n >> 8) & 255, n & 255] : [(n >> 24) | 0xe0, (n >> 16) & 255, (n >> 8) & 255, n & 255];
  return Buffer.concat([Buffer.from(head), data]);
}
function makeReader(onSentence) {
  let buffer = Buffer.alloc(0), words = [], sentenceBytes = 0;
  return chunk => {
    buffer = Buffer.concat([buffer, chunk]);
    while (buffer.length) {
      const b = buffer[0]; let n, h;
      if (b < 0x80) { n = b; h = 1; }
      else if (b < 0xc0) { h = 2; if (buffer.length < h) return; n = ((b & 63) << 8) | buffer[1]; }
      else if (b < 0xe0) { h = 3; if (buffer.length < h) return; n = ((b & 31) << 16) | (buffer[1] << 8) | buffer[2]; }
      else if (b < 0xf0) { h = 4; if (buffer.length < h) return; n = ((b & 15) * 0x1000000) + buffer.readUIntBE(1, 3); }
      else if (b === 0xf0) { h = 5; if (buffer.length < h) return; n = buffer.readUInt32BE(1); }
      else throw new Error('Unsupported RouterOS API length marker.');
      if (n > 16 * 1024 * 1024 || sentenceBytes + n > 32 * 1024 * 1024) throw new Error('RouterOS API response exceeds local limit.');
      if (buffer.length < h + n) return;
      const word = buffer.subarray(h, h + n).toString('utf8'); buffer = buffer.subarray(h + n);
      if (!n) { const complete = words; words = []; sentenceBytes = 0; onSentence(complete); }
      else { words.push(word); sentenceBytes += n; }
    }
  };
}
function commandWords(line) {
  if (Array.isArray(line)) {
    if (!line.length || line.some(v => typeof v !== 'string' || !v)) throw new Error('An API sentence must contain nonempty strings.');
    if (!/^\/[a-zA-Z0-9_/-]+$/.test(line[0]) || line.slice(1).some(w => !/^[=?]/.test(w) && !w.startsWith('.tag='))) throw new Error('Use an API path and separate API attribute/query words.');
    return line;
  }
  if (typeof line !== 'string' || /[;\[\]{}\r\n]/.test(line)) throw new Error('CLI expressions/scripts are unsupported through the API; use SSH.');
  let quoted = false, escaped = false;
  for (const char of line) { if (escaped) { escaped = false; continue; } if (char === '\\') { escaped = true; continue; } if (char === '"') quoted = !quoted; }
  if (quoted || escaped) throw new Error('Unbalanced API command quoting; use an exact JSON sentence.');
  const tokens = line.match(/(?:[^\s"\\]|\\.|"(?:[^"\\]|\\.)*")+/g) || [];
  if (!tokens.length) throw new Error('Empty API command.');
  const firstProperty = tokens.findIndex(t => /^[=?.]/.test(t) || t.includes('='));
  const cut = firstProperty < 0 ? tokens.length : firstProperty;
  const command = '/' + tokens.slice(0, cut).join('/').replace(/^\/+/, '');
  const props = tokens.slice(cut).map(token => {
    if (token.includes('"')) token = token.replace(/"((?:[^"\\]|\\.)*)"/g, (_, text) => text.replace(/\\(["\\])/g, '$1'));
    return /^[=?]/.test(token) || token.startsWith('.tag=') ? token : '=' + token;
  });
  return commandWords([command, ...props]);
}
function fields(words) {
  return Object.fromEntries(words.filter(w => w.startsWith('=')).map(w => { const i = w.indexOf('=', 1); return i < 0 ? [w.slice(1), ''] : [w.slice(1, i), w.slice(i + 1)]; }));
}
async function connect({ host, port, secure, timeout, ca, servername }) {
  const socket = secure ? tls.connect({ host, port, ca: ca ? fs.readFileSync(ca) : undefined, servername: servername || (net.isIP(host) ? undefined : host), rejectUnauthorized: true }) : net.connect({ host, port });
  let pending, connectionError;
  const rejectPending = error => { connectionError = error; if (pending) { clearTimeout(pending.timer); const p = pending; pending = null; p.reject(error); } };
  socket.on('error', rejectPending);
  socket.on('close', () => rejectPending(new Error('API connection closed before completion.')));
  const reader = makeReader(sentence => {
    if (!pending || !sentence.length) return;
    const tag = sentence[0], p = pending;
    if (tag === '!re') { p.rows.push(fields(sentence.slice(1))); return; }
    if (tag === '!trap' || tag === '!fatal') { rejectPending(new Error(`RouterOS ${tag}: ${fields(sentence.slice(1)).message || 'request rejected'}`)); socket.destroy(); return; }
    if (tag === '!done') { clearTimeout(p.timer); pending = null; p.resolve({ rows: p.rows, done: fields(sentence.slice(1)) }); }
  });
  socket.on('data', chunk => { try { reader(chunk); } catch (error) { rejectPending(error); socket.destroy(); } });
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => { socket.destroy(); reject(new Error('API connection timed out.')); }, timeout);
    socket.once('error', error => { clearTimeout(timer); reject(error); });
    socket.once(secure ? 'secureConnect' : 'connect', () => { clearTimeout(timer); resolve(); });
  });
  function request(words) {
    if (connectionError) return Promise.reject(connectionError);
    if (pending) return Promise.reject(new Error('API requests must be sequential.'));
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { rejectPending(new Error('API request timed out; inspect remote state before retrying.')); socket.destroy(); }, timeout);
      pending = { resolve, reject, timer, rows: [] };
      try { socket.write(Buffer.concat([...words.map(encode), Buffer.from([0])])); } catch (error) { rejectPending(error); socket.destroy(); }
    });
  }
  return { request, close: () => socket.destroy() };
}
async function main(argv = process.argv.slice(2)) {
  const opts = {}, commands = [];
  for (const arg of argv) {
    if (!arg.startsWith('--')) { commands.push(arg); continue; }
    const i = arg.indexOf('='), k = arg.slice(2, i < 0 ? undefined : i), v = i < 0 ? true : arg.slice(i + 1);
    if (!['host', 'port', 'user', 'pass', 'tls', 'allow-insecure', 'timeout', 'ca', 'servername', 'json', 'dry-run', 'help'].includes(k)) throw new Error(`Unknown option: --${k}. File upload is supported through SFTP, not this API helper.`);
    opts[k] = v;
  }
  if (opts.help || !commands.length) { console.log('ros-api.js --host=HOST --user=USER [--tls] [--port=8729] [--ca=FILE] [--allow-insecure] [--json] [--dry-run] COMMAND | @FILE\nPassword: MIKROTIK_PASS environment variable (preferred). Modern RouterOS 6.43+ login. Command file: JSON array of API-word arrays, or simple CLI-style command lines. No scripts or uploads.'); return; }
  const host = opts.host || process.env.MIKROTIK_HOST, user = opts.user || process.env.MIKROTIK_USER;
  if (!host || !user) throw new Error('Supply host and user explicitly or through MIKROTIK_HOST/MIKROTIK_USER.');
  const secure = opts['allow-insecure'] !== true;
  if (opts.tls !== undefined && opts.tls !== true) throw new Error('Use --tls or explicit --allow-insecure; TLS verification cannot be disabled.');
  if (opts.tls && !secure) throw new Error('--tls and --allow-insecure conflict.');
  const port = Number(opts.port || process.env.MIKROTIK_API_PORT || (secure ? 8729 : 8728)), timeout = Number(opts.timeout || 20000);
  if (!Number.isInteger(port) || port < 1 || port > 65535 || !Number.isInteger(timeout) || timeout < 100 || timeout > 120000) throw new Error('Invalid API port or timeout.');
  let source = commands;
  if (commands.length === 1 && commands[0].startsWith('@')) {
    const text = fs.readFileSync(commands[0].slice(1), 'utf8').replace(/^\uFEFF/, '');
    source = text.trimStart().startsWith('[') ? JSON.parse(text) : text.split(/\r?\n/).filter(line => line.trim() && !line.trimStart().startsWith('#'));
  }
  if (!Array.isArray(source) || !source.length) throw new Error('Supply at least one command.');
  const sentences = source.map(commandWords);
  if (opts['dry-run']) { console.log(JSON.stringify({ host, user, port, transport: secure ? 'TLS (certificate verified)' : 'plaintext (explicit)', sentences }, null, 2)); return; }
  const password = opts.pass !== undefined ? opts.pass : process.env.MIKROTIK_PASS;
  if (typeof password !== 'string') throw new Error('Set MIKROTIK_PASS for API authentication; no default password is assumed.');
  const api = await connect({ host, port, secure, timeout, ca: opts.ca, servername: opts.servername });
  try {
    const login = await api.request(['/login', '=name=' + user, '=password=' + password]);
    if (login.done.ret) throw new Error('Legacy challenge login is unsupported; use SSH for RouterOS before 6.43.');
    for (const sentence of sentences) {
      const { rows } = await api.request(sentence);
      for (const row of rows) console.log(opts.json ? JSON.stringify(row) : Object.entries(row).map(([k, v]) => `${k}=${v}`).join('  '));
    }
  } finally { api.close(); }
}
if (require.main === module) main().catch(error => { console.error('ERR:', error.message); process.exitCode = 1; });
module.exports = { encode, makeReader, commandWords, fields, connect, main };
