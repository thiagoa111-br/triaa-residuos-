"""Gera estatísticas e pranchas das caixas anotadas, sem modificar o dataset.

Execute da raiz: python -m scripts.auditar_classes
As figuras são evidência para revisão visual; não classificam objetos automaticamente.
"""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import random
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageOps

from preparar_dataset import BASE_DIR, ler_label, ler_yaml, pares, pastas_destino

OUTPUT = BASE_DIR / 'relatorios' / 'revisao_classes_20260922'


def prefixo(caminho):
    if 'organicos' in caminho.parts:
        return 'organicos'
    match = re.match(r'(metal|paper|plastic|glass)', caminho.name, re.I)
    return match[1].lower() if match else 'sem_prefixo'


def figura(amostras, titulo, nome):
    fig, axes = plt.subplots(3, 3, figsize=(12, 12), dpi=120)
    fig.suptitle(titulo + '\nCaixas amarelas: ID revisado; caixas ciano: outros IDs', fontsize=14)
    for ax in axes.flat:
        ax.axis('off')
    for ax, item in zip(axes.flat, amostras):
        with Image.open(item['imagem']) as foto:
            rgb = ImageOps.exif_transpose(foto).convert('RGB')
            largura, altura = rgb.size
            ax.imshow(rgb)
        for classe, coords in item['linhas']:
            x, y, w, h = map(float, coords)
            esquerda, topo = (x - w / 2) * largura, (y - h / 2) * altura
            cor = 'yellow' if classe == item['classe'] else 'cyan'
            ax.add_patch(Rectangle((esquerda, topo), w * largura, h * altura,
                                   fill=False, edgecolor=cor, linewidth=1.5))
            ax.text(esquerda + 3, max(10, topo + 12), str(classe), color='black',
                    fontsize=9, bbox=dict(facecolor=cor, alpha=.85, pad=1))
        ax.set_title(f"{item['codigo']} | {item['split']} | ID {item['classe']}\n"
                     f"{item['imagem'].name.split('.rf.')[0][:42]}", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(OUTPUT / nome)
    plt.close(fig)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    config = ler_yaml(BASE_DIR / 'data.yaml')
    grupos = defaultdict(list)
    contagens = {}
    amostras = []
    for split, (imagens, labels) in pastas_destino(BASE_DIR / 'data.yaml', config).items():
        print(f'Inventariando {split}...', flush=True)
        objetos, fotos_por_classe, prefixos = Counter(), Counter(), defaultdict(Counter)
        arquivos = pares(imagens, labels)
        for foto, label in arquivos:
            linhas = ler_label(label, len(config['names']))
            for classe, _ in linhas:
                objetos[classe] += 1
            for classe in {c for c, _ in linhas}:
                fotos_por_classe[classe] += 1
                prefixos[classe][prefixo(foto)] += 1
                grupos[classe, split].append(dict(imagem=foto, label=label, linhas=linhas,
                                                 classe=classe, split=split))
        contagens[split] = dict(imagens=len(arquivos), objetos=dict(objetos),
                               imagens_por_classe=dict(fotos_por_classe),
                               prefixos_por_classe={k: dict(v) for k, v in prefixos.items()})

    # Prefixos são pistas para selecionar casos contrastantes, não classificadores.
    esperados = {0: 'metal', 1: 'paper', 2: 'plastic', 3: 'glass', 4: 'organicos'}
    for classe in range(len(config['names'])):
        selecionadas, excecoes = [], []
        for split in ('train', 'val', 'test'):
            rng = random.Random(20260922 + classe * 100 + len(split))
            grupo = grupos[classe, split]
            selecionadas.extend(rng.sample(grupo, min(6, len(grupo))))
            candidatas = [a for a in grupo if prefixo(a['imagem']) != esperados[classe]]
            excecoes.extend(rng.sample(candidatas, min(3, len(candidatas))))
        for numero, item in enumerate(selecionadas, 1):
            item = dict(item, codigo=f'C{classe}-{numero:02d}', selecao='aleatoria')
            amostras.append(item)
            selecionadas[numero - 1] = item
        for pagina in range(0, len(selecionadas), 9):
            figura(selecionadas[pagina:pagina + 9], f'Classe ID {classe}: amostra aleatória',
                   f'classe_{classe}_pagina_{pagina // 9 + 1}.jpg')
        for numero, item in enumerate(excecoes, 1):
            item = dict(item, codigo=f'E{classe}-{numero:02d}', selecao='prefixo_diferente')
            amostras.append(item)
            excecoes[numero - 1] = item
        if excecoes:
            figura(excecoes, f'Classe ID {classe}: prefixo do arquivo diferente',
                   f'classe_{classe}_excecoes.jpg')
        print(f'ID {classe}: {len(selecionadas)} amostras aleatórias e {len(excecoes)} casos contrastantes.',
              flush=True)

    (OUTPUT / 'estatisticas.json').write_text(
        json.dumps(dict(configuracao_no_inicio=config['names'], divisoes=contagens),
                   ensure_ascii=False, indent=2), encoding='utf-8')
    with (OUTPUT / 'amostras.csv').open('w', newline='', encoding='utf-8-sig') as arquivo:
        writer = csv.writer(arquivo)
        writer.writerow(['codigo', 'id_classe', 'divisao', 'selecao', 'imagem', 'label'])
        for a in amostras:
            writer.writerow([a['codigo'], a['classe'], a['split'], a['selecao'],
                             a['imagem'].relative_to(BASE_DIR), a['label'].relative_to(BASE_DIR)])
    print(f'Pranchas e inventário: {OUTPUT}', flush=True)


if __name__ == '__main__':
    main()
