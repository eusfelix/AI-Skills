#!/usr/bin/env node
// Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0.
// Derived from the four Toolbox launchers. Calls the Dataplex REST API directly, without npm packages.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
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
const API = 'https://dataplex.googleapis.com/v1/';
const VIEWS = { 1: 'BASIC', 2: 'FULL', 3: 'CUSTOM', 4: 'ALL' };
const ASPECT_TYPE_ENTRIES = ' type=projects/dataplex-types/locations/global/entryTypes/aspecttype';
// The project that the request is attributed to. Search scope and entry projects are only fallbacks.
function attribution(params, env) {
  const named = [params.scope, params.entry, params.resources?.[0]].map(v => /^projects\/([^/]+)/.exec(v ?? '')?.[1]);
  const project = env.DATAPLEX_PROJECT || env.GOOGLE_CLOUD_PROJECT || named.find(Boolean);
  if (!project) throw new Error('Set DATAPLEX_PROJECT to the project ID that the request should be attributed to.');
  if (!/^[A-Za-z0-9][A-Za-z0-9.:-]*$/.test(project)) throw new Error('DATAPLEX_PROJECT must be a project ID or number.');
  return project;
}
function request(tool, params, env = process.env) {
  const project = attribution(params, env);
  // Same meaning as in Google clients. An empty value leaves the header out.
  const quota = env.GOOGLE_CLOUD_QUOTA_PROJECT ?? project;
  const query = new URLSearchParams();
  let location = 'global', method = 'POST', verb = 'searchEntries', body;
  if (tool.startsWith('search_')) {
    query.set('query', params.query + (tool === 'search_aspect_types' ? ASPECT_TYPE_ENTRIES : ''));
    query.set('semanticSearch', 'true');
    for (const key of ['pageSize', 'orderBy', 'scope']) if (params[key]) query.set(key, String(params[key]));
  } else if (tool === 'lookup_entry') {
    [method, verb, location] = ['GET', 'lookupEntry', params.entry.match(resourcePattern)[1]];
    query.set('entry', params.entry);
    query.set('view', VIEWS[params.view]);
    for (const type of params.aspectTypes ?? []) query.append('aspectTypes', type);
  } else {
    [verb, location] = ['lookupContext', params.resources[0].match(resourcePattern)[1]];
    body = { resources: params.resources };
  }
  const parent = `projects/${encodeURIComponent(project)}/locations/${encodeURIComponent(location)}`;
  return { method, url: `${API}${parent}:${verb}${query.size ? `?${query}` : ''}`, quota, body };
}
// Only absolute PATH entries, so a gcloud file in the working directory is never started.
function findGcloud(env, platform = process.platform) {
  const paths = platform === 'win32' ? path.win32 : path.posix;
  const variable = Object.keys(env).find(key => key === 'PATH' || (platform === 'win32' && key.toUpperCase() === 'PATH'));
  const folders = (env[variable] ?? '').split(paths.delimiter).map(folder => folder.replace(/^"|"$/g, ''));
  return folders.filter(folder => paths.isAbsolute(folder))
    .map(folder => paths.join(folder, platform === 'win32' ? 'gcloud.cmd' : 'gcloud')).find(file => fs.existsSync(file));
}
function accessToken(auth, env, timeout) {
  if (env.GOOGLE_OAUTH_ACCESS_TOKEN) return env.GOOGLE_OAUTH_ACCESS_TOKEN.trim();
  const gcloud = findGcloud(env);
  if (!gcloud) throw new Error('Google Cloud CLI not found on PATH. Use an environment that already has it, or set GOOGLE_OAUTH_ACCESS_TOKEN.');
  const args = ['auth', ...(auth === 'adc' ? ['application-default'] : []), 'print-access-token', '--quiet'];
  const options = { env, encoding: 'utf8', timeout, windowsHide: true };
  // A .cmd file needs a shell on Windows. Only the found path and fixed words reach it.
  const result = process.platform === 'win32'
    ? spawnSync(`"${gcloud}" ${args.join(' ')}`, { ...options, shell: true }) : spawnSync(gcloud, args, options);
  const token = result.stdout?.trim();
  if (result.status !== 0 || !token) {
    if (result.error?.code === 'ETIMEDOUT') throw new Error('gcloud timed out while reading credentials.');
    throw new Error(auth === 'adc'
      ? 'No usable Application Default Credentials. The user can run "gcloud auth application-default login", or choose the gcloud account with --auth=gcloud.'
      : 'gcloud has no usable account. The user can run "gcloud auth login".');
  }
  return token;
}
async function call({ method, url, quota, body }, token, signal) {
  const headers = { Authorization: `Bearer ${token}`, Accept: 'application/json' };
  if (quota) headers['x-goog-user-project'] = quota;
  if (body) headers['Content-Type'] = 'application/json';
  let response, text;
  try {
    response = await fetch(url, { method, headers, body: body && JSON.stringify(body), redirect: 'error', signal });
    text = await response.text();
  } catch (error) {
    if (signal.aborted) throw new Error('Request timed out; narrow the search or check connectivity.');
    throw new Error(`Connection to dataplex.googleapis.com failed: ${error.cause?.code || error.message}`);
  }
  let data;
  try { data = JSON.parse(text); } catch { throw new Error(`Unexpected reply from Dataplex (HTTP ${response.status}).`); }
  if (!response.ok) throw new Error(`Dataplex refused the request (HTTP ${response.status} ${data.error?.status ?? ''}): ${data.error?.message ?? 'no detail'}`);
  return data;
}
async function execute(tool, plan, token, signal) {
  const data = await call(plan, token, signal);
  if (tool !== 'search_aspect_types') return data;
  // A search result names the aspect type. Its fields are in the aspect type resource.
  const results = data.results ?? [];
  for (let start = 0; start < results.length; start += 10) {
    await Promise.all(results.slice(start, start + 10).map(async result => {
      const name = result.dataplexEntry?.entrySource?.resource?.match(/projects\/[^/]+\/locations\/[^/]+\/aspectTypes\/[^/?#]+$/)?.[0];
      if (!name) { result.aspectTypeError = 'The result has no aspect type resource name.'; return; }
      try { result.aspectType = await call({ method: 'GET', url: API + name, quota: plan.quota }, token, signal); }
      catch (error) { if (signal.aborted) throw error; result.aspectTypeError = error.message; }
    }));
  }
  return data;
}
async function main(tool, argv = process.argv.slice(2)) {
  if (argv.includes('--help')) { console.log(`${tool}: pass one JSON object, @params.json, or --stdin. Optional --dry-run validates without network/auth; --timeout=120000 bounds runtime; --auth=gcloud uses the gcloud account instead of Application Default Credentials. Needs Node 22+ and an existing Google Cloud CLI, no packages.`); return; }
  let dry = false, timeout = 120000, auth = 'adc', source;
  for (const arg of argv) {
    if (arg === '--dry-run') dry = true;
    else if (arg.startsWith('--timeout=')) timeout = Number(arg.slice(10));
    else if (arg.startsWith('--auth=')) auth = arg.slice(7);
    else if (source === undefined) source = arg;
    else throw new Error('Pass exactly one parameter source.');
  }
  if (!Number.isInteger(timeout) || timeout < 100 || timeout > 600000) throw new Error('Timeout must be 100..600000 milliseconds.');
  if (!['adc', 'gcloud'].includes(auth)) throw new Error('--auth must be adc or gcloud.');
  if (!source) throw new Error('Missing JSON object, @file or --stdin.');
  const raw = source === '--stdin' ? fs.readFileSync(0, 'utf8') : source.startsWith('@') ? fs.readFileSync(source.slice(1), 'utf8') : source;
  let input;
  try { input = JSON.parse(raw.replace(/^\uFEFF/, '')); } catch { throw new Error('Invalid JSON; use @params.json to avoid shell quoting problems.'); }
  const params = validate(tool, input);
  const env = mergeEnv(process.env), plan = request(tool, params, env);
  if (dry) { console.log(JSON.stringify({ tool, parameters: params, request: plan, network: false }, null, 2)); return; }
  const started = Date.now();
  const token = accessToken(auth, env, timeout);
  const signal = AbortSignal.timeout(Math.max(1, timeout - (Date.now() - started)));
  console.log(JSON.stringify(await execute(tool, plan, token, signal), null, 2));
}
function run(tool) { main(tool).catch(error => { console.error('ERR:', error.message); process.exitCode = 1; }); }
module.exports = { validate, mergeEnv, request, findGcloud, execute, main, run };
