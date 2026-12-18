#!/usr/bin/env node
// Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0.
// Refactored from the four bundled Toolbox launchers; package version preserved.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const tools = new Set(['search_entries', 'lookup_entry', 'lookup_context', 'search_aspect_types']);
const resourcePattern = /^projects\/[^/\s]+\/locations\/([^/\s]+)\/entryGroups\/[^/\s]+\/entries\/.+$/;
function validate(tool, input) {
  if (!tools.has(tool)) throw new Error('Unknown catalog tool.');
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new Error('Parameters must be a JSON object.');
  const p = { ...input };
  const allowed = tool === 'search_entries' ? ['query', 'scope', 'pageSize', 'orderBy'] : tool === 'search_aspect_types' ? ['query', 'pageSize', 'orderBy'] : tool === 'lookup_entry' ? ['entry', 'view', 'aspectTypes'] : ['resources'];
  for (const key of Object.keys(p)) if (!allowed.includes(key)) throw new Error(`Unknown parameter: ${key}`);
  if (tool.startsWith('search_')) {
    if (typeof p.query !== 'string' || !p.query.trim()) throw new Error('query must be a nonempty string.');
    p.pageSize ??= 5;
    if (!Number.isInteger(p.pageSize) || p.pageSize < 1 || p.pageSize > 100) throw new Error('pageSize must be 1..100 (local result limit).');
    if (p.orderBy !== undefined && !['relevance', 'last_modified_timestamp', 'last_modified_timestamp asc'].includes(p.orderBy)) throw new Error('Unsupported orderBy.');
    if (p.scope !== undefined && p.scope !== '' && !/^(projects|organizations)\/[^/\s]+$/.test(p.scope)) throw new Error('scope must be projects/ID or organizations/ID.');
  }
  if (tool === 'lookup_entry') {
    if (typeof p.entry !== 'string' || !resourcePattern.test(p.entry)) throw new Error('entry must be a full catalog Entry resource name.');
    p.view ??= 2;
    if (![1, 2, 3, 4].includes(p.view)) throw new Error('view must be 1, 2, 3 or 4.');
    if (p.aspectTypes !== undefined && (!Array.isArray(p.aspectTypes) || p.aspectTypes.some(v => typeof v !== 'string' || !v.trim()))) throw new Error('aspectTypes must be an array of nonempty strings.');
    if (p.aspectTypes?.length && p.view !== 3) throw new Error('aspectTypes requires view=3 (CUSTOM).');
  }
  if (tool === 'lookup_context') {
    if (!Array.isArray(p.resources) || p.resources.length < 1 || p.resources.length > 10) throw new Error('resources must contain 1..10 Entry names.');
    const matches = p.resources.map(r => typeof r === 'string' && r.match(resourcePattern));
    if (matches.some(m => !m)) throw new Error('Every resource must be a full catalog Entry name.');
    if (new Set(matches.map(m => m[1])).size !== 1) throw new Error('All resources must have the same location; group calls by location.');
  }
  return p;
}
function mergeEnv(env) {
  const result = { ...env };
  if (env.CLAUDECODE === '1') {
    for (const [key, value] of Object.entries(env)) if (key.startsWith('CLAUDE_PLUGIN_OPTION_') && result[key.slice(21)] === undefined) result[key.slice(21)] = value;
  }
  return result;
}
function invocation(tool, params, env = process.env) {
  const agent = env.GEMINI_CLI === '1' ? 'skills-geminicli' : env.CLAUDECODE === '1' ? 'skills-claudecode' : env.CODEX_CI === '1' ? 'skills-codex' : 'skills';
  const tail = ['--yes', '@toolbox-sdk/server@1.1.0', '--log-level', 'error', '--prebuilt', 'dataplex', 'invoke', tool, '--user-agent-metadata', agent, JSON.stringify(params)];
  if (process.platform !== 'win32') return { command: 'npx', args: tail };
  // Execute npm's JavaScript entrypoint directly. JSON never enters cmd.exe.
  const candidates = [env.CATALOG_NPM_CLI, path.join(path.dirname(process.execPath), 'node_modules/npm/bin/npm-cli.js'), env.APPDATA && path.join(env.APPDATA, 'npm/node_modules/npm/bin/npm-cli.js')].filter(Boolean);
  const npm = candidates.find(p => fs.existsSync(p));
  if (!npm) throw new Error('npm-cli.js not found. Set CATALOG_NPM_CLI to its absolute path.');
  return { command: process.execPath, args: [npm, 'exec', '--yes', '--', ...tail.slice(1)] };
}
async function main(tool, argv = process.argv.slice(2)) {
  if (argv.includes('--help')) { console.log(`${tool}: pass one JSON object, @params.json, or --stdin. Optional --dry-run validates without network/auth; --timeout=120000 bounds runtime. Node 22+ and npm required.`); return; }
  let dry = false, timeout = 120000, source;
  for (const arg of argv) {
    if (arg === '--dry-run') dry = true;
    else if (arg.startsWith('--timeout=')) timeout = Number(arg.slice(10));
    else if (source === undefined) source = arg;
    else throw new Error('Pass exactly one parameter source.');
  }
  if (!Number.isInteger(timeout) || timeout < 100 || timeout > 600000) throw new Error('Timeout must be 100..600000 milliseconds.');
  if (!source) throw new Error('Missing JSON object, @file or --stdin.');
  const raw = source === '--stdin' ? fs.readFileSync(0, 'utf8') : source.startsWith('@') ? fs.readFileSync(source.slice(1), 'utf8') : source;
  let input;
  try { input = JSON.parse(raw.replace(/^\uFEFF/, '')); } catch { throw new Error('Invalid JSON; use @params.json to avoid shell quoting problems.'); }
  const params = validate(tool, input);
  if (dry) { console.log(JSON.stringify({ tool, parameters: params, package: '@toolbox-sdk/server@1.1.0', network: false }, null, 2)); return; }
  const env = mergeEnv(process.env), plan = invocation(tool, params, env);
  await new Promise((resolve, reject) => {
    const child = spawn(plan.command, plan.args, { env, shell: false, windowsHide: true, stdio: 'inherit' });
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      if (process.platform === 'win32') {
        // Scoped termination: this invocation and its Toolbox descendant only.
        const kill = spawn('taskkill.exe', ['/PID', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore', shell: false });
        kill.on('error', () => child.kill());
      } else child.kill('SIGTERM');
    }, timeout);
    child.once('error', error => { clearTimeout(timer); reject(new Error(`Toolbox launch failed: ${error.code || error.message}`)); });
    child.once('close', (code, signal) => {
      clearTimeout(timer);
      if (timedOut) reject(new Error('Toolbox timed out; narrow the search or check connectivity.'));
      else if (code !== 0) reject(new Error(`Toolbox failed (${signal || code}); inspect its diagnostic above.`));
      else resolve();
    });
  });
}
function run(tool) { main(tool).catch(error => { console.error('ERR:', error.message); process.exitCode = 1; }); }
module.exports = { validate, mergeEnv, invocation, main, run };
