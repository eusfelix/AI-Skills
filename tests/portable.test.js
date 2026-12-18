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
