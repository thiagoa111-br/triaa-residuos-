import { spawn } from 'node:child_process';
import { join } from 'node:path';
import { ROOT, pythonExecutable } from '../src/python.js';

const child = spawn(pythonExecutable(), ['-X', 'utf8', join(ROOT, 'preparar_dataset.py'), ...process.argv.slice(2)], {
  cwd: ROOT, stdio: 'inherit', windowsHide: true,
});
child.on('error', error => { console.error(error.message); process.exitCode = 1; });
child.on('exit', code => { process.exitCode = code ?? 1; });
process.on('SIGINT', () => child.kill('SIGINT'));
process.on('SIGTERM', () => child.kill('SIGTERM'));
