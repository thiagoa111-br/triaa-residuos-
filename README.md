# TRIIA — TypeScript e Node.js

A [metodologia de desenvolvimento](METODOLOGIA.md) relaciona o projeto ao
conteúdo do curso SENAI: funções tipadas, interfaces e classes com
encapsulamento, seguindo o material do módulo 1, semana 7.

O servidor HTTP, as APIs, os relatórios e o acesso ao SQLite são executados em
Node.js, com código-fonte em TypeScript. Python fica responsável pela câmera/OpenCV, inferência YOLO e treinamento.
O servidor inicia e encerra o worker de IA automaticamente; não é preciso iniciar Flask.

## Executar

Requer Node.js 24.15 ou superior e o ambiente Python do projeto, com PyTorch,
Ultralytics e OpenCV. O servidor usa apenas módulos nativos do Node.js.
`npm start` gera o JavaScript em `dist/` usando o suporte nativo do Node e inicia
o servidor. Essa geração remove os tipos; a checagem estática é um comando separado.

```powershell
npm start
```

Acesse **http://127.0.0.1:5000**. A câmera utilizada é a da máquina do servidor.
Ela é aberta quando a página solicita o vídeo e liberada ao fechar a última aba.
Evite executar `app.py`, `captura.py` ou `detector.py` ao mesmo tempo, pois também usam a câmera.
Falhas de câmera ou modelo aparecem no dashboard.

O arquivo `residuos.db` existente é reutilizado sem apagar o histórico. O dashboard
e os novos registros consideram apenas três categorias: `plastico`, `organico` e
`metal`. Registros antigos equivalentes são agrupados nessas categorias; os demais
continuam no SQLite, mas ficam fora das estatísticas e do CSV.

O `best.pt` atual inclui também vidro e rejeito. O worker filtra essas classes e
registra somente plástico, orgânico e metal. O `data.yaml` já declara três classes
para o próximo treinamento. O conjunto do TCC fornece plástico e orgânico; exemplos
de metal foram recuperados do dataset anterior e adicionados às divisões de treino,
validação e teste. Em imagens com outras classes anotadas, essas anotações foram
omitidas na cópia de treino.

Para preparar novos dados compatíveis, siga [o guia do dataset de três categorias](GUIA_ORGANICOS.md).

## Treinamento

```powershell
npm run dataset -- validar
npm run train -- --dry-run
npm run train -- --epochs 75
```

Esses comandos executam o `train.py` existente pelo ambiente virtual. O treinamento
continua em Python e mantém sua configuração adaptativa. Antes do treino real,
confere labels, IDs e exemplos de cada classe em treino e validação. O modo
`--dry-run` exibe somente o perfil de hardware, sem validar os dados nem treinar.
O modelo inicial padrão é `yolo11n.pt`. Depois de treinar,
reinicie o servidor para carregar os pesos atualizados.

## Configuração opcional

Variáveis de ambiente: `PORT` (5000), `HOST` (127.0.0.1), `DB_PATH` (residuos.db
na raiz), `PYTHON_PATH` (executável Python), `MODEL_PATH` (best.pt na raiz) e
`CAMERA_INDEX` (0). O Python de `venv` é detectado automaticamente.

```powershell
$env:PORT = '5001'
npm start
```

## Verificação

```powershell
npm test
```

O teste primeiro gera o JavaScript a partir dos arquivos TypeScript. Para verificar
os tipos com o compilador, instale as dependências de desenvolvimento:

```powershell
npm install
npm run typecheck
```

A geração e os testes de execução funcionam sem o compilador TypeScript.
A checagem estática usa as dependências de desenvolvimento listadas acima. O Node pode emitir um aviso de API experimental
ao usar `stripTypeScriptTypes`.

Edite `server.ts`, `src/*.ts`, `static/script.ts` e `test/server.test.ts`.
`dist/` contém arquivos gerados e não deve ser editado. O navegador continua
recebendo `/static/script.js`, agora gerado a partir de TypeScript.

Os testes usam SQLite em memória e inferência simulada para verificar rotas,
limites de confiança, deduplicação, CSV e stream compartilhado. Não acessam a
câmera nem modificam o banco real. A qualidade da detecção exige validação com
o modelo e as imagens reais.

`app.py` e `banco.py` permanecem como implementação anterior para referência.
O ponto de entrada atual é `server.ts`, executado como `dist/server.js`.
O dataset ativo usa somente plástico, orgânico e metal, nessa ordem de IDs: 0, 1 e 2.

Referência: [SQLite nativo do Node.js](https://nodejs.org/download/release/latest-v24.x/docs/api/sqlite.html).
Configuração de tipos: [referência oficial do TypeScript](https://www.typescriptlang.org/tsconfig/).
