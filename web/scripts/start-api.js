'use strict';

const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const webDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(webDir, '..');
const apiScript = path.join(webDir, 'api', 'api.py');

const candidates = [
  path.join(repoRoot, 'venv', 'Scripts', 'python.exe'),
  path.join(repoRoot, 'venv', 'bin', 'python'),
  path.join(repoRoot, '.venv', 'Scripts', 'python.exe'),
  path.join(repoRoot, '.venv', 'bin', 'python'),
  'python3',
  'python',
];

function resolvePython() {
  for (const candidate of candidates) {
    if (candidate.includes(path.sep)) {
      if (fs.existsSync(candidate)) {
        return candidate;
      }
      continue;
    }
    const probe = spawnSync(candidate, ['--version'], { stdio: 'ignore' });
    if (!probe.error && probe.status === 0) {
      return candidate;
    }
  }
  return null;
}

const pythonBin = resolvePython();
if (!pythonBin) {
  console.error('Aucun interpréteur Python trouvé pour démarrer api/api.py.');
  process.exit(1);
}

const child = spawn(pythonBin, [apiScript], {
  cwd: path.join(webDir, 'api'),
  stdio: 'inherit',
  env: process.env,
});

child.on('exit', (code) => {
  process.exit(code === null ? 1 : code);
});
