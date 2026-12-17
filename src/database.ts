import { DatabaseSync } from 'node:sqlite';
import type { DetectionRow, Statistics } from './types.js';

export const CATEGORIES = ['plastico', 'organico', 'metal'] as const;
export type Category = typeof CATEGORIES[number];

export function normalizeCategory(value: string): Category | null {
  const key = value.replaceAll('\uFFFD', 'a').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('pt-BR')
    .replace(/[ _]+/g, '-');
  const aliases: Record<string, Category> = {
    plastico: 'plastico', plastic: 'plastico', 'plastic-bottle': 'plastico',
    'plastico-botella': 'plastico',
    organico: 'organico', organic: 'organico', 'food-waste': 'organico',
    'organico-fruta': 'organico',
    metal: 'metal', 'metal-lata': 'metal',
  };
  return aliases[key] ?? null;
}

function localTimestamp(date = new Date()) {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

export function openDatabase(path: string) {
  const db = new DatabaseSync(path, { timeout: 5000 });
  db.exec(`CREATE TABLE IF NOT EXISTS deteccoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    categoria TEXT NOT NULL, confianca REAL NOT NULL, data_hora TEXT NOT NULL
  )`);
  const insert = db.prepare('INSERT INTO deteccoes (categoria, confianca, data_hora) VALUES (?, ?, ?)');
  return {
    register(category: string, confidence: number) {
      const normalized = normalizeCategory(category);
      if (!normalized) throw new RangeError(`Categoria fora das três classes: ${category}`);
      insert.run(normalized, confidence, localTimestamp());
    },
    stats(): Statistics {
      const por_categoria: Record<string, number> = Object.fromEntries(CATEGORIES.map(name => [name, 0]));
      for (const row of db.prepare('SELECT categoria, COUNT(*) AS total FROM deteccoes GROUP BY categoria').all()) {
        const category = normalizeCategory(String(row.categoria));
        if (category) por_categoria[category] += Number(row.total);
      }
      const total = Object.values(por_categoria).reduce((sum, count) => sum + count, 0);
      return {
        total_geral: total,
        por_categoria,
      };
    },
    history(): DetectionRow[] {
      return db.prepare('SELECT * FROM deteccoes ORDER BY data_hora DESC, id DESC').all().map(r => ({
        id: Number(r.id), categoria: String(r.categoria), confianca: Number(r.confianca), data_hora: String(r.data_hora),
      })).flatMap(row => {
        const category = normalizeCategory(row.categoria);
        return category ? [{ ...row, categoria: category }] : [];
      });
    },
    close() { db.close(); },
  };
}

export function exportCsv(rows: DetectionRow[]) {
  const escape = (value: string | number) => {
    let text = String(value);
    if (/^[=+@\-\t\r]/.test(text)) text = `'${text}`;
    return `"${text.replaceAll('"', '""')}"`;
  };
  return '\uFEFF' + [['ID', 'Categoria', 'Confianca', 'Data e Hora'],
    ...rows.map(r => [r.id, r.categoria, `${(r.confianca * 100).toFixed(1)}%`, r.data_hora]),
  ].map(row => row.map(escape).join(';')).join('\r\n') + '\r\n';
}
