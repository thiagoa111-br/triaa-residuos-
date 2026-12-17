// O Node 24 remove os tipos sem dependências externas. Não faz checagem estática.
import { stripTypeScriptTypes } from 'node:module';
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
async function compile(relative: string): Promise<void> {
  const source = await readFile(join(root, relative), 'utf8');
  const output = join(root, 'dist', relative.replace(/\.ts$/, '.js'));
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, stripTypeScriptTypes(source, { mode: 'strip' }), 'utf8');
}
await compile('server.ts');
for (const directory of ['src', 'scripts', 'static', 'test']) {
  for (const entry of await readdir(join(root, directory), { withFileTypes: true })) {
    if (entry.isFile() && entry.name.endsWith('.ts') && entry.name !== 'build.ts') {
      await compile(join(directory, entry.name));
    }
  }
}
console.log('TypeScript convertido para JavaScript em dist/.');
