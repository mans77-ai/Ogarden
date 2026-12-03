'use strict';

const path = require('path');
const { spawnSync } = require('child_process');

const args = process.argv.slice(2);
if (args.length === 0) {
  console.error('Usage: node scripts/run-react-scripts.js <start|build|test>');
  process.exit(1);
}

const compatPath = path.resolve(__dirname, 'node-compat.cjs');
const majorNode = Number.parseInt(process.versions.node.split('.')[0], 10);

const existingOptions = process.env.NODE_OPTIONS ? [process.env.NODE_OPTIONS] : [];
if (!existingOptions.join(' ').includes('node-compat.cjs')) {
  existingOptions.push(`--require "${compatPath}"`);
}
if (majorNode >= 17 && !existingOptions.join(' ').includes('--openssl-legacy-provider')) {
  existingOptions.push('--openssl-legacy-provider');
}

const env = {
  ...process.env,
  NODE_OPTIONS: existingOptions.join(' ').trim(),
};

let reactScriptsBin;
try {
  reactScriptsBin = require.resolve('react-scripts/bin/react-scripts.js', {
    paths: [path.resolve(__dirname, '..')],
  });
} catch (err) {
  console.error("react-scripts introuvable. Exécutez 'npm install' dans web/ d'abord.");
  process.exit(1);
}

const result = spawnSync(process.execPath, [reactScriptsBin, ...args], {
  cwd: path.resolve(__dirname, '..'),
  env,
  stdio: 'inherit',
});

if (result.error) {
  console.error(result.error.message);
  process.exit(1);
}

process.exit(result.status === null ? 1 : result.status);
