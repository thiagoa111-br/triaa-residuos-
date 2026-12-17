"""Treinamento TRIIA adaptativo. Use --dry-run para visualizar o perfil."""
import argparse
import gc
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import time

import psutil
import torch
from ultralytics import YOLO
from ultralytics.data.utils import check_det_dataset

from preparar_dataset import validar_dataset

BASE_DIR = Path(__file__).resolve().parent
GIB = 1024 ** 3


def positivo(valor):
    numero = int(valor)
    if numero < 1:
        raise argparse.ArgumentTypeError('Informe um inteiro maior que zero.')
    return numero


def argumentos(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=BASE_DIR / 'data.yaml')
    parser.add_argument('--model', type=Path, default=BASE_DIR / 'yolo11n.pt',
                        help='Pesos iniciais; use best.pt para ajuste fino.')
    parser.add_argument('--device', choices=['auto', 'cpu', '0'], default='auto')
    parser.add_argument('--epochs', type=positivo, default=75)
    parser.add_argument('--imgsz', type=positivo)
    parser.add_argument('--batch', type=positivo)
    parser.add_argument('--threads', type=positivo)
    parser.add_argument('--workers', type=int, choices=range(17))
    parser.add_argument('--cache', choices=['off', 'disk'], default='off')
    parser.add_argument('--dry-run', action='store_true', help='Exibe o perfil sem treinar.')
    args = parser.parse_args(argv)
    if args.imgsz and args.imgsz % 32:
        parser.error('--imgsz precisa ser múltiplo de 32.')
    return args


def liberar_memoria():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def configurar(args):
    memoria = psutil.virtual_memory()
    nucleos = psutil.cpu_count(logical=False) or os.cpu_count() or 1
    cuda = args.device != 'cpu' and torch.cuda.is_available()
    if args.device == '0' and not cuda:
        raise RuntimeError('CUDA indisponível neste PyTorch. Use --device cpu.')
    livre = memoria.available / GIB
    hardware = dict(pytorch=torch.__version__, nucleos_fisicos=nucleos,
                    ram_total_gib=round(memoria.total / GIB, 1),
                    ram_disponivel_gib=round(livre, 1),
                    threads=args.threads or max(1, nucleos - 1))
    # Perfis conservadores; não substituem um benchmark do modelo/dataset.
    if cuda:
        vram_livre, vram_total = torch.cuda.mem_get_info(0)
        hardware.update(gpu=torch.cuda.get_device_name(0),
                        vram_total_gib=round(vram_total / GIB, 1),
                        vram_disponivel_gib=round(vram_livre / GIB, 1))
        batch = 0.5  # AutoBatch: estima lote usando 50% da memória da GPU.
        imgsz = 640 if vram_livre / GIB >= 6 and livre >= 8 else 416
        workers = min(4, max(0, nucleos - 2)) if livre >= 8 else 0
    else:
        batch = 4 if livre >= 8 else (2 if livre >= 4 else 1)
        imgsz = 320
        workers = 0  # Evita cópias extras dos processos na RAM no Windows.
        hardware['gpu'] = 'CPU (CUDA indisponível ou desativada)'
    configs = dict(
        data=str(args.data.resolve()), epochs=args.epochs,
        imgsz=args.imgsz or imgsz, batch=args.batch or batch,
        device=0 if cuda else 'cpu',
        workers=workers if args.workers is None else args.workers,
        cache=False if args.cache == 'off' else 'disk',
        amp=cuda, patience=15, pretrained=True,
        optimizer='AdamW', lr0=0.001, lrf=0.01, cos_lr=True,
        close_mosaic=min(10, args.epochs // 5),
        save=True, save_period=-1, plots=True,
        project=str(BASE_DIR / 'runs'), name='triia_treino', exist_ok=False,
        seed=0, deterministic=True, verbose=True,
    )
    return hardware, configs


def verificar_dataset(yaml_path=None):
    caminho = Path(yaml_path or BASE_DIR / 'data.yaml').resolve()
    if not caminho.is_file():
        raise FileNotFoundError(f'Dataset não encontrado: {caminho}')
    # Valida os caminhos reais do YAML pelas mesmas regras do treinador.
    dados = check_det_dataset(str(caminho), autodownload=False)
    # Impede treinar com IDs fora da faixa ou classes sem exemplos.
    # A correspondência visual entre a caixa e o nome ainda exige revisão humana.
    validar_dataset(caminho)
    return dados


def treinar_modelo(argv=None):
    args = argumentos(argv)
    hardware, configs = configurar(args)
    print(json.dumps(dict(hardware=hardware, treino=configs), indent=2,
                     ensure_ascii=False))
    if args.dry_run:
        return configs
    if not args.model.is_file():
        raise FileNotFoundError(f'Pesos não encontrados: {args.model.resolve()}')
    verificar_dataset(args.data)
    os.environ['OMP_NUM_THREADS'] = str(hardware['threads'])
    torch.set_num_threads(hardware['threads'])
    liberar_memoria()
    inicio = time.monotonic()
    try:
        model = YOLO(str(args.model.resolve()))
        results = model.train(**configs)
        pasta = Path(model.trainer.save_dir)
        (pasta / 'hardware.json').write_text(
            json.dumps(hardware, indent=2, ensure_ascii=False), encoding='utf-8')
        melhor = Path(model.trainer.best)
        if melhor.is_file():
            destino = BASE_DIR / 'best.pt'
            if destino.exists():
                shutil.copy2(destino, pasta / 'best_anterior.pt')
            temporario = BASE_DIR / 'best.tmp.pt'
            shutil.copy2(melhor, temporario)
            temporario.replace(destino)
            print(f'Melhor modelo atualizado: {destino}')
        print(f'Treino concluído em {(time.monotonic() - inicio) / 60:.1f} minutos.')
        print(f'Resultados: {pasta}')
        return results
    except (torch.OutOfMemoryError, MemoryError):
        print('Memória insuficiente. Tente --batch 1 --imgsz 320 --workers 0.')
        raise
    finally:
        liberar_memoria()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    try:
        treinar_modelo()
    except KeyboardInterrupt:
        print('\nTreinamento interrompido pelo usuário.')
        raise SystemExit(130)
