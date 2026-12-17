import { createServer } from 'node:http';
import type { ServerResponse } from 'node:http';
import type { InferenceService } from './src/types.js';
import { readFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openDatabase, exportCsv, normalizeCategory } from './src/database.js';
import { Inference } from './src/inference.js';
import { ROOT } from './src/python.js';

export function createApp({ dbPath = process.env.DB_PATH || join(ROOT, 'residuos.db'), inference = new Inference() }: { dbPath?: string; inference?: InferenceService } = {}) {
  const database = openDatabase(dbPath);
  const viewers = new Set<ServerResponse>();
  let lastRecord = 0;
  const recent: { category: string; confidence: number; time: number }[] = [];
  let closed = false;
  inference.on('frame', jpeg => {
    const packet = Buffer.concat([Buffer.from(`--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${jpeg.length}\r\n\r\n`), jpeg, Buffer.from('\r\n')]);
    for (const viewer of viewers) {
      // Descarta frames para clientes lentos, sem acumular vídeo em memória.
      if (!viewer.destroyed && viewer.writableLength === 0) viewer.write(packet);
    }
  });
  inference.on('detection', detection => {
    if (closed) return;
    const { categoria: rawCategory, confianca } = detection;
    const categoria = normalizeCategory(rawCategory);
    const now = Date.now() / 1000;
    if (!categoria ||
        !Number.isFinite(confianca) || confianca < inference.confidence || confianca > 1) return;
    if (now - lastRecord <= 2 || recent.some(r => r.category === categoria && Math.abs(r.confidence - confianca) < 0.1 && now - r.time < 3)) return;
    try {
      database.register(categoria, confianca);
      lastRecord = now;
      recent.push({ category: categoria, confidence: confianca, time: now });
      if (recent.length > 5) recent.shift();
    } catch (error) { console.error('Erro ao registrar detecção:', error instanceof Error ? error.message : String(error)); }
  });

  const json = (res: ServerResponse, code: number, body: unknown) => {
    res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(JSON.stringify(body));
  };
  const server = createServer(async (req, res) => {
    try {
      const path = new URL(req.url || '/', 'http://localhost').pathname;
      if (req.method === 'GET' && (path === '/' || path === '/static/script.js')) {
        const html = path === '/';
        const content = await readFile(join(ROOT, html ? 'templates/index.html' : 'dist/static/script.js'));
        res.writeHead(200, { 'Content-Type': html ? 'text/html; charset=utf-8' : 'text/javascript; charset=utf-8' });
        return res.end(content);
      }
      if (req.method === 'GET' && path === '/api/estatisticas') return json(res, 200, database.stats());
      if (req.method === 'GET' && path === '/api/status') return json(res, 200, {
        status: inference.state, mensagem: inference.message,
        confianca: inference.confidence, ultimo_registro: lastRecord,
      });
      if (req.method === 'GET' && path === '/api/exportar_relatorio') {
        const csv = exportCsv(database.history());
        res.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': 'attachment;filename=relatorio_triia.csv' });
        return res.end(csv);
      }
      if (req.method === 'POST' && path === '/api/set_confianca') {
        // O dashboard é local; não aceita mudanças solicitadas por outro site.
        if (req.headers.origin && req.headers.origin !== `http://${req.headers.host}`) return json(res, 403, { status: 'erro', mensagem: 'Origem não permitida.' });
        const chunks: Buffer[] = [];
        let bodyBytes = 0;
        for await (const chunk of req) {
          const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
          bodyBytes += buffer.length;
          if (bodyBytes > 4096) return json(res, 413, { status: 'erro', mensagem: 'Requisição muito grande.' });
          chunks.push(buffer);
        }
        const body = Buffer.concat(chunks).toString('utf8');
        let data: unknown;
        try { data = JSON.parse(body); } catch { return json(res, 400, { status: 'erro', mensagem: 'JSON inválido.' }); }
        const value = data && typeof data === 'object' && 'confianca' in data ? data.confianca : undefined;
        if (typeof value !== 'number' || !Number.isFinite(value) || value < 0.1 || value > 0.9) return json(res, 400, { status: 'erro', mensagem: 'A confiança deve ser um número entre 0.1 e 0.9.' });
        inference.setConfidence(value);
        return json(res, 200, { status: 'sucesso', confianca: value });
      }
      if (req.method === 'GET' && path === '/video_feed') {
        res.writeHead(200, { 'Content-Type': 'multipart/x-mixed-replace; boundary=frame', 'Cache-Control': 'no-store' });
        res.flushHeaders();
        viewers.add(res);
        res.on('close', () => {
          viewers.delete(res);
          if (!viewers.size) inference.stop();
        });
        inference.start();
        return;
      }
      json(res, 404, { status: 'erro', mensagem: 'Rota não encontrada.' });
    } catch (error) {
      console.error(error);
      if (!res.headersSent) json(res, 500, { status: 'erro', mensagem: 'Erro interno do servidor.' });
      else res.end();
    }
  });
  function close() {
    if (closed) return;
    closed = true;
    inference.stop();
    for (const viewer of viewers) viewer.end();
    server.close();
    server.closeIdleConnections();
    database.close();
  }
  return { server, close };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const app = createApp();
  const port = Number(process.env.PORT || 5000);
  const host = process.env.HOST || '127.0.0.1';
  app.server.on('error', error => {
    console.error(`Não foi possível iniciar: ${error.message}`);
    app.close();
    process.exitCode = 1;
  });
  app.server.listen(port, host, () => console.log(`TRIIA Node.js: http://${host}:${port}`));
  process.on('SIGINT', () => app.close());
  process.on('SIGTERM', () => app.close());
}
