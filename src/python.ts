import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

// Este módulo é executado de dist/src após a compilação.
export const ROOT = fileURLToPath(new URL('../../', import.meta.url));
export function pythonExecutable() {
  const local = join(ROOT, 'venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  return process.env.PYTHON_PATH || (existsSync(local) ? local : (process.platform === 'win32' ? 'python' : 'python3'));
}
