#!/usr/bin/env node
'use strict';
// Backward-compatible screenshot entrypoint; shares tab matching and timeout handling.
require('./brave').main(['screenshot', ...process.argv.slice(2)]).catch(error => {
  console.error('ERR:', error.message); process.exitCode = 1;
});
