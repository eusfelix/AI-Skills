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
  if (knownHosts) args.push('-o', `UserKnownHostsFile=${path.resolve(knownHosts)}`);
  if (key) args.push('-i', path.resolve(key));
  if (!password) args.push('-o', 'BatchMode=yes');
  args.push(`${user}@${router}`);
  let stdin;
  if (command.startsWith('@')) {
    stdin = fs.readFileSync(command.slice(1), 'utf8').replace(/^\uFEFF/, '');
    if (!stdin.trim()) throw new Error('Command file is empty.');
    if (!stdin.endsWith('\n')) stdin += '\n';
  } else args.push(command);
  return { args, stdin, timeout };
}
async function main() {
  if (!process.argv.includes('--stdin')) throw new Error('Use ros.ps1 or pass configuration JSON through --stdin.');
  const input = JSON.parse(fs.readFileSync(0, 'utf8').replace(/^\uFEFF/, ''));
  const config = plan(input);
  if (input.dryRun) { console.log(JSON.stringify({ executable: 'ssh', args: config.args, stdin: config.stdin, timeoutSeconds: config.timeout, authentication: input.password ? 'password via child environment' : 'key/agent' }, null, 2)); return; }
  const env = { ...process.env };
  if (input.password) {
    if (process.platform !== 'win32') throw new Error('Bundled password askpass supports Windows; use key authentication here.');
    env.MT_PASS = input.password;
    env.SSH_ASKPASS = path.join(__dirname, 'askpass.cmd');
    env.SSH_ASKPASS_REQUIRE = 'force';
  }
  await new Promise((resolve, reject) => {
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
  });
}
if (require.main === module) main().catch(error => { console.error('ERR:', error.message); process.exitCode = 1; });
module.exports = { plan };
