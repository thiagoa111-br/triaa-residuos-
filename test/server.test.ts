import test from 'node:test';
import assert from 'node:assert/strict';
import { EventEmitter, once } from 'node:events';
import childProcess from 'node:child_process';
import type { ChildProcessWithoutNullStreams } from 'node:child_process';
import { syncBuiltinESMExports } from 'node:module';
import { PassThrough } from 'node:stream';
import { Inference } from '../src/inference.js';
import { createApp } from '../server.js';
import { openDatabase, exportCsv } from '../src/database.js';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import type { InferenceEvents, InferenceService, InferenceState } from '../src/types.js';

class FakeInference extends EventEmitter<InferenceEvents> implements InferenceService {
  state: InferenceState = 'parado'; message = ''; confidence = 0.5; starts = 0; stops = 0;
  start() { if (this.state === 'rodando') return; this.starts++; this.state = 'rodando'; }
  stop() { this.stops++; this.state = 'parado'; }
  setConfidence(value: number) { this.confidence = value; }
}

test('Mensagens de um worker encerrado não alteram a nova sessão', t => {
  const workers: (EventEmitter & { stdin: PassThrough; stdout: PassThrough; stderr: PassThrough; kill(): boolean })[] = [];
  t.mock.method(childProcess, 'spawn', () => {
    const worker = Object.assign(new EventEmitter(), {
      stdin: new PassThrough(), stdout: new PassThrough(), stderr: new PassThrough(),
      kill: () => true,
    });
    workers.push(worker);
    return worker as unknown as ChildProcessWithoutNullStreams;
  });
  syncBuiltinESMExports();
  const inference = new Inference();
  let frames = 0;
  inference.on('frame', () => frames++);
  try {
    inference.start();
    inference.message = 'Mensagem antiga';
    inference.stop();
    assert.equal(inference.message, '');
    inference.start();
    workers[0].stdout.write(JSON.stringify({ type: 'frame', jpeg: 'anBlZw==' }) + '\n');
    workers[0].emit('error', new Error('Erro antigo'));
    workers[0].emit('close', 1);
    assert.equal(inference.state, 'iniciando');
    assert.equal(inference.message, '');
    assert.equal(frames, 0);
    workers[1].stdout.write(JSON.stringify({ type: 'frame', jpeg: 'anBlZw==' }) + '\n');
    assert.equal(inference.state, 'rodando');
    assert.equal(frames, 1);
  } finally {
    inference.stop();
    for (const worker of workers) {
      worker.emit('close', 0);
      worker.stdin.destroy();
      worker.stdout.destroy();
      worker.stderr.destroy();
    }
    t.mock.restoreAll();
    syncBuiltinESMExports();
  }
});

test('Reabrir o banco mantém os registros existentes', () => {
  const directory = mkdtempSync(join(tmpdir(), 'triia-test-'));
  let db: ReturnType<typeof openDatabase> | undefined;
  try {
    const path = join(directory, 'residuos.db');
    db = openDatabase(path);
    db.register('plástico', 0.95);
    const original = db.history();
    db.close();
    db = openDatabase(path);
    assert.deepEqual(db.history(), original);
    db.register('metal', 0.8);
    assert.equal(db.stats().total_geral, 2);
  } finally {
    db?.close();
    rmSync(directory, { recursive: true, force: true });
  }
});

test('SQLite mantém apenas as três categorias e exporta CSV escapado', () => {
  const db = openDatabase(':memory:');
  try {
    db.register('plastic', 0.91);
    db.register('plástico', 0.8);
    db.register('metal', 0.7);
    assert.deepEqual(db.stats(), { total_geral: 3, por_categoria: { plastico: 2, organico: 0, metal: 1 } });
    const csv = exportCsv(db.history());
    assert.match(csv, /91\.0%/);
    assert.match(csv, /"plastico"/);
    assert.match(exportCsv([{ id: 1, categoria: '=CMD()', confianca: 1, data_hora: '' }]), /'=CMD/);
  } finally { db.close(); }
});

test('APIs, validação, registro sem duplicatas e streaming compartilhado', async () => {
  const inference = new FakeInference();
  const app = createApp({ dbPath: ':memory:', inference });
  app.server.listen(0, '127.0.0.1');
  await once(app.server, 'listening');
  const address = app.server.address();
  assert.ok(address && typeof address === 'object');
  const base = `http://127.0.0.1:${address.port}`;
  try {
    assert.match(await (await fetch(base)).text(), /src="\/static\/script.js"/);
    assert.equal((await fetch(base + '/static/script.js')).status, 200);
    assert.equal((await fetch(base + '/residuos.db')).status, 404);
    for (const value of [null, '0.5', true, 0.09, 0.91]) {
      const response = await fetch(base + '/api/set_confianca', { method: 'POST', body: JSON.stringify({ confianca: value }) });
      assert.equal(response.status, 400);
    }
    assert.equal((await fetch(base + '/api/set_confianca', { method: 'POST', body: '{' })).status, 400);
    assert.equal((await fetch(base + '/api/set_confianca', { method: 'POST', body: 'x'.repeat(5000) })).status, 413);
    assert.equal((await fetch(base + '/api/set_confianca', {
      method: 'POST', body: JSON.stringify({ confianca: 0.6, nota: 'á'.repeat(2100) }),
    })).status, 413);
    assert.equal((await fetch(base + '/api/set_confianca', { method: 'POST', headers: { Origin: 'https://example.com' }, body: '{"confianca":0.6}' })).status, 403);
    assert.equal((await fetch(base + '/api/set_confianca', { method: 'POST', body: '{"confianca":0.6}' })).status, 200);
    inference.emit('detection', { categoria: 'vidro', confianca: 0.55 });
    inference.emit('detection', { categoria: 'plastic', confianca: 0.85 });
    inference.emit('detection', { categoria: 'plastic', confianca: 0.85 });
    const stats = await (await fetch(base + '/api/estatisticas')).json();
    assert.equal(stats.total_geral, 1);
    assert.equal(stats.por_categoria.plastico, 1);
    assert.match(await (await fetch(base + '/api/exportar_relatorio')).text(), /85\.0%/);
    const video1 = await fetch(base + '/video_feed');
    const video2 = await fetch(base + '/video_feed');
    assert.equal(inference.starts, 1);
    assert.ok(video1.body && video2.body);
    const reader1 = video1.body.getReader();
    const reader2 = video2.body.getReader();
    inference.emit('frame', Buffer.from('jpeg-test'));
    const frame1 = await reader1.read();
    const frame2 = await reader2.read();
    assert.ok(frame1.value && frame2.value);
    assert.match(Buffer.from(frame1.value).toString(), /Content-Type: image\/jpeg[\s\S]*jpeg-test/);
    assert.match(Buffer.from(frame2.value).toString(), /jpeg-test/);
    await reader1.cancel();
    assert.equal((await (await fetch(base + '/api/status')).json()).status, 'rodando');
    await reader2.cancel();
  } finally { app.close(); }
});
