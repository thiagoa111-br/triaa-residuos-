# Metodologia de desenvolvimento do TRIIA

## Referência didática

O desenvolvimento do TRIIA passa a adotar como referência didática o conteúdo
estudado no curso SENAI de Desenvolvimento Back-End Node, seguindo a progressão
do material **Desenvolvedor Back-End Node T4 — M1S07 — Aulas** enviado pelo aluno.
O material aborda TypeScript no módulo 1, semana 7, em três aulas: funções
tipadas, interfaces e classes com modificadores de acesso.

Essa referência orienta a escrita e a explicação do código TypeScript. Ela não
estabelece, neste conjunto de slides, uma arquitetura específica de servidor,
um framework web ou uma tecnologia de inteligência artificial. Node.js, SQLite
e a integração com Python são escolhas do TRIIA e não devem ser apresentadas
como exigências desse material.

## Sequência de aplicação

### 1. Funções tipadas — aula 01, páginas 1–37

Primeiro, identificar as entradas, o processamento e a saída de cada função.
Declarar os tipos dos parâmetros e explicitar o retorno das funções principais.
Utilizar `void` nas ações sem retorno e `Promise<T>` quando a implementação
assíncrona exigir essa representação — este último é um recurso adicional usado
no projeto, não um assunto desenvolvido nesta aula.

Preferir funções nomeadas para operações principais e arrow functions para
operações curtas e callbacks. Usar `type` quando uma assinatura de função for
reaproveitada. Parâmetros opcionais devem representar informações que realmente
podem faltar; valores padrão devem representar o comportamento esperado na
ausência de um argumento. Evitar `any`.

No TRIIA, essa etapa se aplica ao registro das detecções, à consulta de
estatísticas, à exportação CSV e à atualização do limite de confiança.

### 2. Interfaces — aula 02, páginas 38–72

Definir o formato dos dados antes de implementar as operações que os utilizam.
Reutilizar interfaces nos parâmetros, retornos e listas, evitando repetir a
mesma estrutura em diversas funções. Usar `extends` quando um contrato
acrescentar informações a outro e `readonly` para propriedades que não devem
ser reatribuídas pelo código consumidor.

No TRIIA, `Detection` representa uma previsão, `DetectionRow` acrescenta os
dados do registro persistido e `Statistics` descreve as contagens apresentadas
no dashboard. Esses contratos estão em `src/types.ts`.

Interfaces e `readonly` atuam na checagem estática; não validam automaticamente
JSON recebido pela API ou pelo processo Python. Por isso, a aplicação também
verifica esses dados durante a execução.

### 3. Classes e encapsulamento — aula 03, páginas 73–101

Quando houver estado e comportamento relacionados, utilizar classes com
propriedades declaradas, inicialização clara e métodos tipados. Aplicar
`public` às operações disponíveis ao restante do sistema, `private` aos
detalhes internos e `protected` somente quando uma classe derivada precisar
acessar esses detalhes. Não criar uma hierarquia apenas para demonstrar herança.

Usar `implements` para garantir que uma classe ofereça os métodos de um
contrato. Distinguir esse uso de `extends`: implementar exige cumprir um
contrato; estender uma classe permite herdar implementação.

No TRIIA, a classe `Inference` reúne o comportamento de iniciar e encerrar o
processo Python e transmitir o limite de confiança. Ela implementa
`InferenceService` e estende `EventEmitter`. A API de eventos é um recurso
adicional do Node.js utilizado pelo projeto.

## Correspondência com a implementação atual

| Conteúdo dos slides | Aplicação no TRIIA | Situação |
| --- | --- | --- |
| Parâmetros tipados e retorno, p. 11–19 | Funções em `src/database.ts`, `server.ts` e `static/script.ts` | Parâmetros tipados; alguns retornos ainda são inferidos |
| Arrow functions e assinatura com `type`, p. 21–27 | Callbacks das rotas e eventos | Arrow functions presentes; criar aliases de função somente quando houver reutilização |
| Opcionais e valores padrão, p. 28–33 | Opções de `createApp` | Implementados |
| Interfaces em dados e listas, p. 47–54 | `Detection`, `DetectionRow` e `Statistics` | Implementadas |
| `readonly`, p. 59–62 e 94 | Identificador de um registro | Possível ajuste; `DetectionRow.id` ainda não está marcado como `readonly` |
| Extensão de interfaces, p. 63–68 | `DetectionRow extends Detection` | Implementada |
| Classes e métodos, p. 79–84 | `Inference` em `src/inference.ts` | Implementados; alguns retornos ainda são inferidos |
| Modificadores e encapsulamento, p. 85–92 | Estado interno do processo de inferência | Ajuste pendente: as propriedades da classe ainda são públicas |
| `implements` e diferença para `extends`, p. 95–96 | `Inference implements InferenceService` | Implementado |

Essa tabela registra o estado observado ao analisar o material. Ela não declara
como concluídas as adaptações ainda pendentes.

## Forma de conduzir as próximas alterações

Para cada funcionalidade, apresentar o problema que ela resolve, definir os
tipos de entrada e saída, implementar o comportamento e verificar o resultado.
Relacionar a explicação ao tópico correspondente da aula, usando exemplos de
resíduos, detecções e estatísticas. Introduzir recursos adicionais quando forem
necessários, explicando sua finalidade e distinguindo-os do conteúdo já estudado.

Exercícios de loja, escola e contas bancárias presentes nos slides são exemplos
didáticos; não são requisitos funcionais do TRIIA. Novos materiais do curso
poderão complementar esta sequência conforme forem enviados.

## Verificação e limites

O projeto possui testes de execução para persistência, APIs, exportação CSV,
validação de confiança e transmissão de vídeo simulada. Na migração anterior,
os três testes passaram. Eles não demonstram a precisão do modelo nem
substituem testes da webcam real.

O comando `npm run build` remove os tipos e gera JavaScript; não realiza a
checagem estática ensinada no curso. Para essa checagem, o projeto disponibiliza
`npm run typecheck`, que exige instalar as dependências de desenvolvimento.
Essa instalação não foi autorizada na etapa anterior, portanto a checagem
estática permanece pendente.

A parte de treinamento e inferência continua em Python. A metodologia baseada
nesses slides se aplica à camada TypeScript e à organização de seus contratos;
não descreve um método de treinamento de redes neurais.

## Fonte

Material fornecido pelo aluno: *Desenvolvedor Back-End Node T4 — M1S07 — Aulas*,
módulo 1, semana 7, aulas 01–03. Referências acima usam a numeração impressa nos
slides. Arquivo consultado: `Desenvolvedor Back-End Node T4 - M1S07 - Aulas.pdf`.
Autoria e data editorial não foram identificadas no texto extraído; não foram
presumidas para elaborar uma referência acadêmica.
