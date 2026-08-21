"""Agrupa IDs antigos de anotacoes em uma classe comum.

Revise ``mapa_classes`` antes de usar este script com organico, reciclavel e
rejeito, pois o mapa atual pertence a uma configuracao antiga.
"""

import os
import glob

def agrupar_classes():
    """Percorre os labels YOLO e substitui IDs conforme o mapa definido."""

    # As tres pastas precisam seguir a mesma convencao de anotacao.
    pastas_labels = ['dataset/train/labels', 'dataset/valid/labels', 'dataset/test/labels']

    # Este mapa e legado e deve ser atualizado quando as novas classes forem definidas.
    mapa_classes = {
        '8': '8',  # Plastico-Bolsa -> 8
        '9': '8',  # Plastico-Botella -> 8
        '10': '8'  # Plastico-tapers -> 8
    }

    contador = 0
    print("Iniciando a padronização das classes...")

    for pasta in pastas_labels:
        if not os.path.exists(pasta):
            continue
            
        arquivos_txt = glob.glob(os.path.join(pasta, '*.txt'))
        
        for arquivo in arquivos_txt:
            with open(arquivo, 'r') as f:
                linhas = f.readlines()
                
            novas_linhas = []
            alterou = False
            
            for linha in linhas:
                partes = linha.strip().split()
                if not partes:
                    continue
                    
                id_antigo = partes[0]
                
                # Substitui somente o primeiro campo, que e o ID da classe YOLO.
                if id_antigo in mapa_classes:
                    novo_id = mapa_classes[id_antigo]
                    if novo_id != id_antigo:
                        partes[0] = novo_id
                        alterou = True
                        
                novas_linhas.append(" ".join(partes) + "\n")
                
            if alterou:
                with open(arquivo, 'w') as f:
                    f.writelines(novas_linhas)
                contador += 1

    print(f"Pronto! {contador} arquivos tiveram seus rotulos agrupados.")

if __name__ == "__main__":
    agrupar_classes()