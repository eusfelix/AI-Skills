'use strict';
// Offline only. No router, npm download or cloud identity required.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { plan, fromArgs, withAuthentication } = require('../skills/mikrotik/scripts/ssh');
const common = ['--router=192.0.2.1', '--user=operator'];
const probe = '/system resource print';

function cli(script, args, input) {
  const file = path.join(__dirname, '../skills', script);
  return JSON.parse(execFileSync(process.execPath, [file, ...args], {
    input, encoding: 'utf8', timeout: 5000,
    env: { ...process.env, MIKROTIK_PASS: 'dummy-fixture', MIKROTIK_KEY: '' },
  }));
}

test('OpenSSH argument boundaries and strict host verification', () => {
  const args = [...common, '--port=2200', '--key=work/key file', '--known-hosts=work/known hosts', '--dry-run', probe];
  const output = cli('mikrotik/scripts/ssh.js', args);
  assert.ok(output.args.includes('BatchMode=yes'));
  assert.ok(output.args.includes('StrictHostKeyChecking=yes'));
  assert.ok(output.args.includes(path.resolve('work/key file')));
  assert.ok(output.args.some(arg => arg.endsWith('/known hosts"')));
  assert.deepEqual(output.args.slice(-2), ['operator@192.0.2.1', probe]);
  assert.throws(() => plan(fromArgs([...common, '--port=65536', probe])));
  assert.throws(() => fromArgs([...common, '--password-env', probe], {}));
  assert.throws(() => plan(fromArgs(['--router=-bad', '--user=operator', probe])));
});

test('UTF-8 command file with spaces, BOM and Windows line endings', t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'skill-test-'));
  const file = path.join(dir, 'verificare rețea.rsc');
  t.after(() => { fs.unlinkSync(file); fs.rmdirSync(dir); });
  fs.writeFileSync(file, '\uFEFF:put "țară"\r\n' + probe);
  const output = cli('mikrotik/scripts/ssh.js', [...common, '--dry-run', '@' + file]);
  assert.equal(output.stdin, ':put "țară"\n' + probe + '\n');
});

test('password opt-in and legacy stdin adapter keep credentials out of dry runs', () => {
  const output = cli('mikrotik/scripts/ssh.js', [...common, '--password-env', '--dry-run', probe]);
  assert.ok(!JSON.stringify(output).includes('dummy-fixture'));
  const legacy = { router: '192.0.2.1', user: 'operator', command: probe, password: 'dummy-fixture', dryRun: true };
  assert.deepEqual(cli('mikrotik/scripts/ssh.js', ['--stdin'], JSON.stringify(legacy)), output);
});

test('askpass uses a child environment and cleans up on failure', async () => {
  const fixture = 'sample $() % & text';
  let shim;
  await assert.rejects(withAuthentication(fixture, async env => {
    shim = env.SSH_ASKPASS;
    assert.equal(env.SSH_ASKPASS_REQUIRE, 'force');
    assert.equal(env.MIKROTIK_PASS, undefined);
    assert.ok(!fs.readFileSync(shim, 'utf8').includes(fixture));
    if (process.platform !== 'win32') {
      assert.equal(fs.statSync(shim).mode & 0o077, 0);
      assert.equal(execFileSync(shim, [], { env, encoding: 'utf8' }), fixture + '\n');
    } else assert.equal(path.basename(shim), 'askpass.cmd');
    throw new Error('test failure path');
  }), /test failure path/);
  if (process.platform !== 'win32') assert.ok(!fs.existsSync(shim));
});

test('RouterOS API and catalog lookups can be previewed offline', () => {
  const api = cli('mikrotik/scripts/ros-api.js', ['--host=192.0.2.1', '--user=operator', '--dry-run', probe]);
  assert.equal(api.port, 8729);
  assert.equal(api.sentences[0][0], '/system/resource/print');
  const data = { query: 'name:școală', scope: 'projects/example', pageSize: 5 };
  const lookup = cli('knowledge-catalog-discovery/scripts/search_entries.js', ['--dry-run', '--stdin'], JSON.stringify(data));
  assert.equal(lookup.network, false);
  assert.equal(lookup.parameters.query, data.query);
});

test('OpenCode vault plugin fills only the matching site and masks later output', async () => {
  const box = fs.mkdtempSync(path.join(os.tmpdir(), 'vault-plugin-'));
  try {
    // The host supplies effect. This stand-in lets the plugin run without OpenCode or a download.
    const effect = path.join(box, 'node_modules/effect');
    fs.mkdirSync(effect, { recursive: true });
    fs.writeFileSync(path.join(effect, 'package.json'), '{"type":"module","exports":"./index.js"}');
    fs.writeFileSync(path.join(effect, 'index.js'), 'export const Effect = { runPromise: (value) => value }');
    // Stands in for vault.py hand and checks the site the same way.
    const helper = path.join(box, 'helper.cjs');
    fs.writeFileSync(helper, `const key = require('fs').readFileSync(0);
      const args = process.argv.slice(2);
      if (args[args.indexOf('--origin') + 1] !== 'https://shop.test') {
        console.error(JSON.stringify({ error: 'wrong-site:SHOP' })); process.exit(2);
      }
      const raw = Buffer.from(JSON.stringify({ values: { user: 'ana', password: 'demo-"pw"-1' },
        masks: ['demo-"pw"-1'], secret: ['password'] }));
      console.log(JSON.stringify({ name: 'SHOP', sealed: raw.map((b, i) => b ^ key[i]).toString('base64') }));`);
    const source = fs.readFileSync(path.join(__dirname, '../skills/secrets-vault/scripts/opencode_browser.js'), 'utf8');
    assert.ok(source.includes('const SETTINGS = null'));
    const file = path.join(box, 'plugin.mjs');
    fs.writeFileSync(file, source
      .replace('const SETTINGS = null', `const SETTINGS = ${JSON.stringify({ python: process.execPath, vault: helper })}`)
      .replace('["-I", "-B", SETTINGS.vault', '[SETTINGS.vault'));
    const plugin = (await import(require('node:url').pathToFileURL(file))).default;
    let tool;
    let after;
    await plugin.setup({ location: { directory: box }, tool: {
      transform: async (edit) => edit({ namespace() {}, add: (item) => { tool = item; } }),
      hook: async (name, callback) => { assert.equal(name, 'execute.after'); after = callback; },
    } });
    const filled = [];
    const typed = {};
    let lose = 0;
    const page = (site, frame = site) => ({ tool: { call: async (name, input) => {
      if (name === 'browser.frames') return { output: { frames: [{ id: '0', url: `${frame}/login` }] } };
      if (name === 'browser.evaluate' && input.script.includes('.length'))
        return { output: { value: (typed[input.ref] ?? '').length } };
      if (name === 'browser.evaluate')
        return { output: { value: `${site} ${input.ref === 'e2' ? 'password' : 'text'}` } };
      assert.equal(name, 'browser.fill');
      filled.push([input.ref, input.text]);
      typed[input.ref] = lose-- > 0 ? '' : input.text;
      return { output: {} };
    } } });
    const ask = (fields, context) => tool.execute({ tabID: 't', name: 'shop', fields }, context);
    await assert.rejects(ask({ password: 'e2' }, page('https://evil.test')), /wrong-site/);
    await assert.rejects(ask({ password: 'e2' }, page('https://shop.test', 'https://evil.test')), /wrong-site/);
    await assert.rejects(ask({ password: 'e1' }, page('https://shop.test')), /not-a-password-field/);
    assert.deepEqual(filled, []);
    const result = await ask({ user: 'e1', password: 'e2' }, page('https://shop.test'));
    assert.deepEqual(filled, [['e1', 'ana'], ['e2', 'demo-"pw"-1']]);
    assert.ok(!JSON.stringify(result).includes('demo-'));
    lose = 1; // The browser reports success, but the first field stays empty.
    filled.length = 0;
    await ask({ user: 'e1', password: 'e2' }, page('https://shop.test'));
    assert.deepEqual(filled.map(([ref]) => ref), ['e1', 'e2', 'e1']);
    lose = 9;
    await assert.rejects(ask({ password: 'e2' }, page('https://shop.test')), /fill-failed:password/);
    const event = { status: 'completed', result: { output: { value: 'x demo-"pw"-1' }, content: 'demo-\\"pw\\"-1' } };
    await after(event);
    assert.deepEqual(event.result, { output: { value: 'x [SHOP]' }, content: '[SHOP]' });
    const failure = { status: 'error', error: new Error('page said demo-"pw"-1') };
    await after(failure);
    assert.equal(failure.error.message, 'page said [SHOP]');
  } finally {
    fs.rmSync(box, { recursive: true, force: true });
  }
});
