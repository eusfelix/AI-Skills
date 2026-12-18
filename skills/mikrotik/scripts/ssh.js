#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
function plan(input) {
  const { router, user, command, key, knownHosts, password } = input;
  const port = Number(input.port ?? 22), timeout = Number(input.timeout ?? 60), connectTimeout = Number(input.connectTimeout ?? 10);
  if (typeof router !== 'string' || !/^[a-zA-Z0-9_[\].:%-]+$/.test(router) || router.startsWith('-')) throw new Error('A host or IP must be supplied; no URL or embedded username.');
  if (typeof user !== 'string' || !/^[a-zA-Z0-9_.+-]+$/.test(user) || user.startsWith('-')) throw new Error('Supply the router username explicitly.');
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Invalid SSH port.');
  if (!Number.isInteger(timeout) || timeout < 1 || timeout > 600 || !Number.isInteger(connectTimeout) || connectTimeout < 1 || connectTimeout > 120) throw new Error('Invalid SSH timeout.');
  if (typeof command !== 'string' || !command.trim()) throw new Error('Supply a RouterOS command or @command-file.');
  const args = ['-T', '-p', String(port), '-o', 'StrictHostKeyChecking=yes', '-o', `ConnectTimeout=${connectTimeout}`, '-o', 'ConnectionAttempts=1', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2', '-o', 'NumberOfPasswordPrompts=1', '-o', 'LogLevel=ERROR'];
  if (knownHosts) {
    const file = path.resolve(knownHosts).split(path.sep).join('/');
    if (/["\r\n]/.test(file)) throw new Error('Invalid known-hosts filename.');
    args.push('-o', 'UserKnownHostsFile="' + file + '"');
  }
  if (key) args.push('-i', path.resolve(key));
  if (!password) args.push('-o', 'BatchMode=yes');
  else if (!key) args.push('-o', 'PreferredAuthentications=password');
  args.push(`${user}@${router}`);
  let stdin;
  if (command.startsWith('@')) {
    stdin = fs.readFileSync(command.slice(1), 'utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
    if (!stdin.trim()) throw new Error('Command file is empty.');
    if (!stdin.endsWith('\n')) stdin += '\n';
  } else args.push(command);
  return { args, stdin, timeout };
}
function fromArgs(argv, env = process.env) {
  const options = Object.fromEntries(['router', 'user', 'port', 'key', 'known-hosts', 'connect-timeout', 'timeout']
    .map(name => [name, { type: 'string' }]));
  options['dry-run'] = options['password-env'] = { type: 'boolean' };
  const { values, positionals } = require('node:util').parseArgs({ args: argv, options, allowPositionals: true });
  if (positionals.length !== 1) throw new Error('Supply one quoted command or @file. See --help.');
  const passwordMode = values['password-env'];
  if (passwordMode && !env.MIKROTIK_PASS) throw new Error('Missing MIKROTIK_PASS.');
  if (passwordMode && values.key) throw new Error('Choose a key or --password-env.');
  return {
    router: values.router, user: values.user ?? env.MIKROTIK_USER, port: values.port,
    key: passwordMode ? undefined : values.key ?? env.MIKROTIK_KEY,
    knownHosts: values['known-hosts'], connectTimeout: values['connect-timeout'],
    timeout: values.timeout, command: positionals[0], dryRun: values['dry-run'],
    password: passwordMode ? env.MIKROTIK_PASS : undefined,
  };
}

async function withAuthentication(password, run) {
  const env = { ...process.env };
  delete env.MIKROTIK_PASS;
  delete env.MT_PASS;
  if (!password) return run(env);
  if (typeof password !== 'string' || /[\r\n\0]/.test(password)) throw new Error('Expected a single-line password.');
  env.MT_PASS = password;
  env.SSH_ASKPASS_REQUIRE = 'force';
  if (process.platform === 'win32') {
    env.SSH_ASKPASS = path.join(__dirname, 'askpass.cmd');
    return run(env);
  }
  // Downloaded skills may lose executable bits. Only the non-secret shim touches disk.
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'ros-askpass-'));
  const shim = path.join(dir, 'askpass');
  try {
    fs.writeFileSync(shim, "#!/bin/sh\nprintf '%s\\n' \"$MT_PASS\"\n", { flag: 'wx', mode: 0o700 });
    return await run({ ...env, SSH_ASKPASS: shim });
  } finally {
    fs.rmSync(shim, { force: true });
    fs.rmdirSync(dir);
  }
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv.length === 1 && argv[0] === '--help') {
    console.log("node ssh.js --router=HOST --user=USER [--port=22] [--key=FILE | --password-env] [--known-hosts=FILE] [--connect-timeout=10] [--timeout=60] [--dry-run] 'COMMAND' | @FILE");
    return;
  }
  const input = argv.length === 1 && argv[0] === '--stdin'
    ? JSON.parse(fs.readFileSync(0, 'utf8').replace(/^\uFEFF/, ''))
    : fromArgs(argv);
  const config = plan(input);
  if (input.dryRun) { console.log(JSON.stringify({ executable: 'ssh', args: config.args, stdin: config.stdin, timeoutSeconds: config.timeout, authentication: input.password ? 'password via child environment' : 'key/agent' }, null, 2)); return; }
  await withAuthentication(input.password, env => new Promise((resolve, reject) => {
    const child = spawn('ssh', config.args, { env, shell: false, windowsHide: true, stdio: ['pipe', 'inherit', 'inherit'] });
    let timedOut = false;
    const timer = setTimeout(() => { timedOut = true; child.kill(); }, config.timeout * 1000);
    child.once('error', error => { clearTimeout(timer); reject(new Error(`SSH launch failed: ${error.code || error.message}`)); });
    child.stdin.on('error', () => { /* SSH diagnostics and exit determine the outcome. */ });
    child.stdin.end(config.stdin || '');
    child.once('close', (code, signal) => {
      clearTimeout(timer);
      if (timedOut) reject(new Error('SSH runtime limit exceeded. Remote outcome is uncertain; inspect state before retrying.'));
      else if (code !== 0) reject(new Error(`SSH exited ${signal || code}; inspect the router diagnostic above.`));
      else resolve();
    });
  }));
}
if (require.main === module) main().catch(error => { console.error('ERR:', error.message); process.exitCode = 1; });
module.exports = { plan, fromArgs, withAuthentication };
