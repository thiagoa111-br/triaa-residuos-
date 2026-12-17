import type { EventEmitter } from 'node:events';

export interface Detection { categoria: string; confianca: number }
export interface DetectionRow extends Detection { id: number; data_hora: string }
export interface Statistics { total_geral: number; por_categoria: Record<string, number> }
export type InferenceState = 'parado' | 'iniciando' | 'rodando' | 'erro';
export interface InferenceEvents { frame: [Buffer]; detection: [Detection] }
export interface InferenceService extends EventEmitter<InferenceEvents> {
  state: InferenceState;
  message: string;
  confidence: number;
  start(): void;
  stop(): void;
  setConfidence(value: number): void;
}
