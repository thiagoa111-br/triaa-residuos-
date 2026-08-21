"""Treinamento do modelo YOLO usado pelo sistema TRIIA."""

import os
import torch
from ultralytics import YOLO

def treinar_modelo():
    """Treina o modelo e salva os resultados em ``runs``."""

    # Caminhos absolutos evitam falhas quando o script e chamado de outra pasta.
    caminho_yaml = os.path.abspath("dataset/data.yaml")
    caminho_modelo = os.path.abspath("best.pt")

    print(f"Procurando arquivo de configuração em: {caminho_yaml}")

    # Interrompe cedo se o arquivo de configuracao do dataset nao existir.
    if not os.path.exists(caminho_yaml):
        print(f"❌ ERRO: O arquivo '{caminho_yaml}' não foi encontrado! Verifique a pasta 'dataset'.")
        return

    if not os.path.exists(caminho_modelo):
        print(f"⚠️ AVISO: '{caminho_modelo}' não encontrado na raiz. Usando 'yolo11n.pt' base...")
        modelo_para_carregar = "yolo11n.pt"
    else:
        modelo_para_carregar = caminho_modelo

    # Usa GPU CUDA quando disponivel; caso contrario, usa o processador.
    dispositivo = 0 if torch.cuda.is_available() else "cpu"
    print(f"🖥️ Dispositivo selecionado para o treino: {dispositivo}")

    print("Iniciando treinamento a partir do conhecimento anterior (Transfer Learning)...")

    # Parte de pesos existentes para aproveitar transfer learning.
    model = YOLO(modelo_para_carregar)

    # Registre estes parametros no artigo para permitir reproducibilidade.
    model.train(
        data=caminho_yaml,
        epochs=50,
        imgsz=640,
        batch=16,
        device=dispositivo,
        project="runs",                  # Salva na pasta 'runs' dentro da raiz do projeto (C:\triia\runs)
        name="triia_residuos_model_v2"   # Nome da pasta de saída do treino
    )

if __name__ == "__main__":
    treinar_modelo()