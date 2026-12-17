# Dataset de três categorias

O dataset ativo do TRIIA trabalha somente com:

| ID | Categoria |
|---:|---|
| 0 | `plastico` |
| 1 | `organico` |
| 2 | `metal` |

A origem TCC fornece plástico e orgânico. Para incluir metal, foram reaproveitadas
imagens do dataset anterior com anotações de metal; labels de vidro, papel e outras
classes foram removidas das cópias ativas. O dataset anterior completo está preservado
em `backups/dataset_triia_20261217_081222`.

## Estado atual

- Treino: 3.990 imagens; 2.007 objetos plásticos, 3.343 orgânicos e 4.263 metálicos.
- Validação: 659 imagens; 488 objetos plásticos, 724 orgânicos e 306 metálicos.
- Teste: 106 imagens, todas com objetos metálicos. O conjunto TCC não tinha divisão
  de teste; por isso, avalie plástico e orgânico também com imagens novas antes de
  considerar o modelo validado para uso real.
- `residuos.db` foi preservado. O dashboard agrupa registros históricos equivalentes
  nas três categorias e omite categorias antigas fora desse escopo; os registros
  originais continuam no SQLite.

## Validar e treinar

Antes de treinar, confira labels, IDs e classes:

```powershell
npm.cmd run dataset -- validar
```

Para treinar com a configuração adaptativa do projeto:

```powershell
npm.cmd run train -- --epochs 75
```

O `best.pt` atual ainda contém classes adicionais. O worker limita as detecções e os
registros a plástico, orgânico e metal. Depois de treinar, reinicie o servidor para
carregar os novos pesos.

Ao acrescentar dados, use labels YOLO de detecção com IDs 0, 1 e 2 nessa ordem,
sem reutilizar uma divisão de treino em validação ou teste. Rode a validação antes
do treinamento. Mantenha uma cópia de segurança antes de substituir o dataset.
