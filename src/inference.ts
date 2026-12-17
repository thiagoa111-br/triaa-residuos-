import { EventEmitter } from 'node:events';
import { spawn } from 'node:child_process';
import type { ChildProcessWithoutNullStreams } from 'node:child_process';
import type { Detection, InferenceEvents, InferenceService, InferenceState } from './types.js';
import { createInterface } from 'node:readline';
import { join } from 'node:path';
import { ROOT, pythonExecutable } from './python.js';

export class Inference extends EventEmitter<InferenceEvents> implements InferenceService {
  state: InferenceState = 'parado';
  message = '';
  confidence = 0.5;
  child: ChildProcessWithoutNullStreams | null = null;

  start() {
    if (this.child) return;
    this.state = 'iniciando';
    this.message = '';
    const child = spawn(pythonExecutable(), ['-u', join(ROOT, 'inference_worker.py')], {
      cwd: ROOT, windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'],
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    });
    this.child = child;
    child.stdin.on('error', () => {}); // O processo pode encerrar durante um comando.
    child.stderr.on('data', data => process.stderr.write(data));
    const lines = createInterface({ input: child.stdout });
    lines.on('line', line => {
      if (this.child !== child) return;
      try {
        const event: unknown = JSON.parse(line);
        if (!event || typeof event !== 'object' || !('type' in event)) return;
        if (event.type === 'frame') {
          if (!('jpeg' in event) || typeof event.jpeg !== 'string') return;
          this.state = 'rodando';
          this.message = '';
          this.emit('frame', Buffer.from(event.jpeg, 'base64'));
          if ('detection' in event && isDetection(event.detection)) this.emit('detection', event.detection);
        } else if (event.type === 'status') {
          if (!('status' in event) || !isState(event.status)) return;
          this.state = event.status;
          this.message = 'message' in event && typeof event.message === 'string' ? event.message : '';
        }
      } catch (error) {
        console.error('Falha ao processar mensagem da IA:', error instanceof Error ? error.message : String(error));
      }
    });
    child.on('error', error => {
      if (this.child !== child) return;
      this.state = 'erro';
      this.message = `Não foi possível iniciar Python: ${error.message}`;
    });
    child.on('close', code => {
      lines.close();
      if (this.child !== child) return;
      this.child = null;
      if (this.state !== 'erro') {
        this.state = code === 0 ? 'parado' : 'erro';
        this.message = code === 0 ? '' : `Processo de IA encerrou (código ${code}).`;
      }
    });
    this.setConfidence(this.confidence);
  }

  setConfidence(value: number) {
    this.confidence = value;
    if (this.child?.stdin.writable) this.child.stdin.write(JSON.stringify({ confidence: value }) + '\n');
  }

  stop() {
    const child = this.child;
    if (!child) return;
    this.child = null;
    this.state = 'parado';
    this.message = '';
    child.stdin.end();
    const timer = setTimeout(() => child.kill(), 2000);
    timer.unref();
    child.once('close', () => clearTimeout(timer));
  }
}

function isState(value: unknown): value is InferenceState {
  return value === 'parado' || value === 'iniciando' || value === 'rodando' || value === 'erro';
}
function isDetection(value: unknown): value is Detection {
  return !!value && typeof value === 'object' && 'categoria' in value &&
    typeof value.categoria === 'string' && 'confianca' in value &&
    typeof value.confianca === 'number' && Number.isFinite(value.confianca);
}
