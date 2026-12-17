"""Confere labels YOLO e importa um dataset de organicos sem alterar a origem."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
import shutil
import unicodedata

import yaml

BASE_DIR = Path(__file__).resolve().parent
EXTENSOES = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tif', '.tiff'}


def normalizar(nome):
    texto = ''.join(c for c in unicodedata.normalize('NFKD', nome.casefold())
                    if not unicodedata.combining(c)).strip()
    return 'organico' if texto in {'organicos', 'organic', 'organic waste'} else texto


def ler_yaml(caminho):
    with Path(caminho).open(encoding='utf-8-sig') as arquivo:
        dados = yaml.safe_load(arquivo)
    if not isinstance(dados, dict):
        raise ValueError(f'{caminho}: YAML precisa conter names e os caminhos do dataset.')
    nomes = dados.get('names')
    if isinstance(nomes, dict):
        if set(nomes) != set(range(len(nomes))):
            raise ValueError(f'{caminho}: IDs de names precisam ser consecutivos a partir de 0.')
        nomes = [nomes[i] for i in range(len(nomes))]
    if not isinstance(nomes, list) or not nomes or any(
            not isinstance(n, str) or not n.strip() for n in nomes):
        raise ValueError(f'{caminho}: names precisa listar os nomes das classes.')
    if dados.get('nc', len(nomes)) != len(nomes):
        raise ValueError(f'{caminho}: nc difere da quantidade de nomes.')
    if len({normalizar(n) for n in nomes}) != len(nomes):
        raise ValueError(f'{caminho}: existem nomes de classes repetidos.')
    dados['names'] = nomes
    return dados


def pastas_destino(caminho, dados):
    # O projeto usa path absoluto, evitando diferenças na resolução pelo YOLO.
    raiz = Path(dados.get('path') or Path(caminho).resolve().parent)
    if not raiz.is_absolute():
        raise ValueError('Use um path absoluto no YAML de destino, como C:/triia/dataset.')
    pastas = {}
    for split in ('train', 'val', 'test'):
        valor = dados.get(split)
        if not valor and split == 'test':
            continue
        if not isinstance(valor, str):
            raise ValueError(f'{split}: informe uma pasta de imagens no YAML.')
        imagens = (raiz / valor).resolve()
        if imagens.name != 'images':
            raise ValueError(f'{split}: a pasta precisa terminar em /images.')
        pastas[split] = (imagens, imagens.with_name('labels'))
    return pastas


def indexar(pasta, extensoes):
    if not pasta.is_dir():
        raise ValueError(f'Pasta não encontrada: {pasta}')
    arquivos = {}
    for arquivo in sorted(pasta.rglob('*')):
        if arquivo.is_file() and arquivo.suffix.lower() in extensoes:
            chave = arquivo.relative_to(pasta).with_suffix('').as_posix().casefold()
            if chave in arquivos:
                raise ValueError(f'Dois arquivos usam a mesma label: {arquivos[chave]} e {arquivo}')
            arquivos[chave] = arquivo
    return arquivos


def pares(imagens, labels):
    fotos = indexar(imagens, EXTENSOES)
    anotacoes = indexar(labels, {'.txt'})
    if not fotos:
        raise ValueError(f'Nenhuma imagem encontrada em {imagens}')
    faltam = fotos.keys() - anotacoes.keys()
    sobram = anotacoes.keys() - fotos.keys()
    if faltam or sobram:
        exemplos = ', '.join(sorted(faltam | sobram)[:3])
        raise ValueError(f'{imagens.parent}: {len(faltam)} imagens sem label, '
                         f'{len(sobram)} labels sem imagem. Exemplos: {exemplos}. '
                         'Para uma imagem sem objetos, use uma label vazia.')
    return [(foto, anotacoes[chave]) for chave, foto in fotos.items()]


def ler_label(caminho, nc):
    linhas = []
    for numero, linha in enumerate(caminho.read_text(encoding='utf-8-sig').splitlines(), 1):
        campos = linha.split()
        if not campos:
            continue
        try:
            if len(campos) != 5:
                raise ValueError
            classe = int(campos[0])
            valores = [float(v) for v in campos[1:]]
            if not 0 <= classe < nc or not all(math.isfinite(v) and 0 <= v <= 1 for v in valores):
                raise ValueError
            if valores[2] <= 0 or valores[3] <= 0:
                raise ValueError
        except ValueError:
            raise ValueError(
                f'{caminho}:{numero}: esperado ID entre 0 e {nc - 1} e '
                'x_centro y_centro largura altura normalizados entre 0 e 1, '
                'com largura e altura positivas. Exporte em YOLO de detecção.'
            ) from None
        linhas.append((classe, campos[1:]))
    return linhas


def validar_dataset(caminho, exigir_classes=True):
    dados = ler_yaml(caminho)
    nomes = dados['names']
    faltantes = []
    resumo = {}
    for split, (imagens, labels) in pastas_destino(caminho, dados).items():
        print(f'Conferindo {split}...', flush=True)
        arquivos = pares(imagens, labels)
        contagem = Counter()
        vazias = 0
        for _, label in arquivos:
            linhas = ler_label(label, len(nomes))
            contagem.update(classe for classe, _ in linhas)
            vazias += not linhas
        resumo[split] = dict(imagens=len(arquivos), objetos=dict(contagem), vazias=vazias)
        print(f'  {len(arquivos)} imagens; {vazias} labels vazias. Objetos: ' +
              ', '.join(f'{i}={nome}: {contagem[i]}' for i, nome in enumerate(nomes)),
              flush=True)
        if split in ('train', 'val'):
            faltantes.extend(f'{split}: {nome}' for i, nome in enumerate(nomes) if not contagem[i])
    if faltantes:
        mensagem = 'Classes sem exemplos anotados: ' + '; '.join(faltantes)
        if exigir_classes:
            raise ValueError(mensagem + '. Importe os dados antes de treinar.')
        print('AVISO: ' + mensagem, flush=True)
    return resumo


@dataclass
class Copia:
    imagem: Path
    destino_imagem: Path
    destino_label: Path
    texto: str


def hash_imagem(caminho):
    with caminho.open('rb') as arquivo:
        return hashlib.file_digest(arquivo, 'sha256').hexdigest()


def planejar_importacao(origem, destino_yaml, mapeamentos=None):
    origem = Path(origem).resolve()
    fonte = ler_yaml(origem / 'data.yaml')
    destino = ler_yaml(destino_yaml)
    lookup = {normalizar(nome): i for i, nome in enumerate(destino['names'])}
    conversoes = {}
    nomes_origem = {normalizar(nome) for nome in fonte['names']}
    for entrada in mapeamentos or []:
        nome_origem, separador, nome_destino = entrada.partition('=')
        origem_normalizada = normalizar(nome_origem)
        destino_normalizado = normalizar(nome_destino)
        if not separador or origem_normalizada not in nomes_origem or destino_normalizado not in lookup:
            raise ValueError(f'Mapeamento inválido: {entrada!r}. Use NOME_ORIGEM=NOME_DESTINO '
                             'com nomes presentes nos respectivos arquivos data.yaml.')
        if origem_normalizada in conversoes:
            raise ValueError(f'Mapeamento repetido para {nome_origem!r}.')
        conversoes[origem_normalizada] = destino_normalizado
    mapa = {}
    for i, nome in enumerate(fonte['names']):
        normalizado = conversoes.get(normalizar(nome), normalizar(nome))
        if normalizado not in lookup:
            raise ValueError(f'Classe de origem sem correspondência: {i}={nome!r}. '
                             'Confira os nomes nos dois arquivos data.yaml.')
        mapa[i] = lookup[normalizado]
    id_organico = lookup.get('organico')
    if id_organico is None or id_organico not in mapa.values():
        raise ValueError('Nenhuma classe de origem corresponde a orgânico. '
                         'Confira os nomes ou use --mapear NOME_ORIGEM=orgânico.')
    print('Conversão: ' + ', '.join(
        f'{i} ({fonte["names"][i]}) -> {novo} ({destino["names"][novo]})'
        for i, novo in mapa.items()), flush=True)
    pastas = pastas_destino(destino_yaml, destino)
    copias, repetidas, hashes = [], 0, {}
    for split, (dest_imagens, dest_labels) in pastas.items():
        if origem == dest_imagens or origem in dest_imagens.parents or dest_imagens.parent in origem.parents:
            raise ValueError('A origem precisa ficar separada do dataset de destino.')
        pasta = origem / ('valid' if split == 'val' else split)
        if split == 'val' and not pasta.exists():
            pasta = origem / 'val'
        if split == 'test' and not pasta.exists():
            print('Origem sem test; mantendo o teste existente.', flush=True)
            continue
        arquivos = pares(pasta / 'images', pasta / 'labels')
        organicos = 0
        for foto, label in arquivos:
            linhas = ler_label(label, len(fonte['names']))
            organicos += sum(mapa[classe] == id_organico for classe, _ in linhas)
            texto = ''.join(f'{mapa[classe]} {" ".join(coords)}\n' for classe, coords in linhas)
            relativa = foto.relative_to(pasta / 'images')
            alvo_imagem = dest_imagens / 'organicos' / relativa
            alvo_label = dest_labels / 'organicos' / relativa.with_suffix('.txt')
            digest = hash_imagem(foto)
            if digest in hashes and hashes[digest] != split:
                raise ValueError(f'A mesma imagem aparece em {hashes[digest]} e {split}: {foto}. '
                                 'Separe treino, validação e teste sem repetir imagens.')
            hashes[digest] = split
            if alvo_imagem.exists() or alvo_label.exists():
                if (alvo_imagem.is_file() and alvo_label.is_file()
                        and hash_imagem(alvo_imagem) == digest
                        and alvo_label.read_text(encoding='utf-8-sig') == texto):
                    repetidas += 1
                    continue
                raise ValueError(f'Destino já existe com conteúdo diferente: {alvo_imagem}. '
                                 'Nenhum arquivo será sobrescrito.')
            copias.append(Copia(foto, alvo_imagem, alvo_label, texto))
        if split in ('train', 'val') and not organicos:
            raise ValueError(f'{split}: nenhuma anotação de orgânico na origem.')
        print(f'{split}: {len(arquivos)} pares conferidos; {organicos} objetos orgânicos.', flush=True)
    return copias, repetidas


def importar(origem, destino_yaml, aplicar=False, mapeamentos=None):
    # Toda a validação e detecção de conflitos termina antes da primeira cópia.
    copias, repetidas = planejar_importacao(origem, destino_yaml, mapeamentos)
    print(f'{len(copias)} pares novos; {repetidas} já importados.', flush=True)
    if not aplicar:
        print('Prévia concluída. Para copiar, repita o comando acrescentando --aplicar.')
        return
    for copia in copias:
        copia.destino_imagem.parent.mkdir(parents=True, exist_ok=True)
        copia.destino_label.parent.mkdir(parents=True, exist_ok=True)
        criados = []
        try:
            with copia.destino_label.open('x', encoding='utf-8', newline='\n') as label:
                criados.append(copia.destino_label)
                label.write(copia.texto)
            with copia.imagem.open('rb') as fonte, copia.destino_imagem.open('xb') as alvo:
                criados.append(copia.destino_imagem)
                shutil.copyfileobj(fonte, alvo)
        except BaseException:
            for caminho in criados:
                caminho.unlink()
            raise
    print('Importação concluída. Execute validar antes de treinar.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=BASE_DIR / 'data.yaml',
                        help='YAML de destino (padrão: data.yaml do projeto).')
    comandos = parser.add_subparsers(dest='comando', required=True)
    validar = comandos.add_parser('validar', help='Confere pares, IDs, coordenadas e classes ausentes.')
    validar.add_argument('--permitir-classes-ausentes', action='store_true',
                         help='Permite conferir o dataset antes de importar orgânicos.')
    copiar = comandos.add_parser('importar', help='Prévia da importação de um dataset extraído.')
    copiar.add_argument('origem', type=Path, help='Pasta que contém data.yaml, train, valid e test.')
    copiar.add_argument('--aplicar', action='store_true', help='Copia os pares após validar a origem.')
    copiar.add_argument('--mapear', action='append', default=[], metavar='ORIGEM=DESTINO',
                        help='Conversão explícita de uma classe; pode ser repetida. Ex.: manzana=orgânico.')
    args = parser.parse_args(argv)
    try:
        if args.comando == 'validar':
            validar_dataset(args.data, exigir_classes=not args.permitir_classes_ausentes)
        else:
            importar(args.origem, args.data, args.aplicar, args.mapear)
    except (ValueError, OSError, yaml.YAMLError) as erro:
        parser.exit(1, f'Erro: {erro}\n')


if __name__ == '__main__':
    main()
