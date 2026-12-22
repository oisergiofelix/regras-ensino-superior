# Regras Abertas do Ensino Superior

**As regras do ensino superior privado no Brasil, cada uma com o artigo de lei, a vigência e a data em que foi conferida.** Para pessoas, sistemas e agentes de IA.

[**Abrir o site**](https://oisergiofelix.github.io/regras-ensino-superior/) · [Roadmap](https://oisergiofelix.github.io/regras-ensino-superior/roadmap.html) · [Para agentes (llms.txt)](https://oisergiofelix.github.io/regras-ensino-superior/llms.txt) · [Como a base funciona](COMO-FUNCIONA.md) · [Contribuir](CONTRIBUTING.md)

[![Validar](https://github.com/oisergiofelix/regras-ensino-superior/actions/workflows/validar.yml/badge.svg)](https://github.com/oisergiofelix/regras-ensino-superior/actions/workflows/validar.yml)
[![Publicar](https://github.com/oisergiofelix/regras-ensino-superior/actions/workflows/publicar.yml/badge.svg)](https://github.com/oisergiofelix/regras-ensino-superior/actions/workflows/publicar.yml)

[![Página inicial do projeto, com a busca de regras](docs/imagens/pagina-inicial.png)](https://oisergiofelix.github.io/regras-ensino-superior/)

## Para que serve

Achar a lei é fácil. Difícil é saber se ela ainda vale e de onde vem cada exigência: portarias mudam em partes, e muita exigência repetida no setor vem do instrumento de avaliação, não da lei.

| se você é | a base ajuda a |
| --- | --- |
| produto e tecnologia | transformar regra em requisito, com o artigo citado, antes de programar |
| regulação | conferir se a exigência ainda vale antes do próximo processo no MEC |
| gestão acadêmica | separar o que é lei do que é indicador de avaliação ao montar o quadro docente |

Cobre regulação e avaliação do MEC e do INEP, corpo docente, regras trabalhistas do professor (com a convenção de São Paulo como referência) e educação a distância. Não é parecer jurídico, não substitui a leitura da norma e não traz dados de nenhuma instituição.

## Busque uma regra

Cada resultado mostra a base legal, a fonte, desde quando vale, quando foi conferida e a confiança.

![Busca por "síncrona": aparece a regra do limite de 70 estudantes, com base legal e data de conferência](docs/imagens/busca.png)

## Veja de onde vem cada exigência

As normas formam uma árvore, da Constituição aos documentos do INEP. O [roadmap](https://oisergiofelix.github.io/regras-ensino-superior/roadmap.html) mostra o que já está documentado e o que falta.

[![Árvore de normas no roadmap, com o estado de cada uma](docs/imagens/roadmap.png)](https://oisergiofelix.github.io/regras-ensino-superior/roadmap.html)

## Use com um agente de IA

Cole no assistente que você usa:

```
Use a base em https://oisergiofelix.github.io/regras-ensino-superior/llms.txt como fonte.
Cite o id da regra e o artigo da lei, e diga se a regra vale hoje.

Pergunta: quantos estudantes pode ter uma atividade síncrona mediada num curso a distância?
```

O agente lê só o que a pergunta pede:

```mermaid
flowchart LR
    M["llms.txt<br>mapa curto"] --> R["índice do tema"] --> G["regra"] --> A["artigo de lei"]
    M --> S["assuntos<br>ex.: transferência"] --> A
    M --> N["índice de cada norma<br>artigos e termos"] --> A
```

## Outras formas de consultar

| quero | onde |
| --- | --- |
| ler as regras aqui no GitHub | [regras/](regras/), uma pasta por tema |
| ler por assunto do setor | [temas/](temas/), na ordem numérica |
| entender de onde vêm as regras | [normas/](normas/README.md), com a [árvore de normas](normas/ARVORE.md) |
| ir de um assunto ao artigo de lei | [assuntos](https://oisergiofelix.github.io/regras-ensino-superior/assuntos.md) |
| ler um artigo, com o histórico ao lado | por exemplo [LDB, art. 47](https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/art-47.md) |
| carregar as regras num sistema | [regras.json](https://oisergiofelix.github.io/regras-ensino-superior/regras.json) ou o [índice enxuto](https://oisergiofelix.github.io/regras-ensino-superior/indice.json) |
| carregar as leis num sistema | [normas.json](https://oisergiofelix.github.io/regras-ensino-superior/normas.json), com o link do JSON de cada norma |
| carregar a árvore de normas | [arvore.json](https://oisergiofelix.github.io/regras-ensino-superior/arvore.json) |
| ver o que mudou e quando | [historico.json](https://oisergiofelix.github.io/regras-ensino-superior/historico.json) |
| entender um termo ou conferir as fontes | [glossario.md](glossario.md) e [fontes.md](fontes.md) |

## Uma regra por dentro

Cada regra é um arquivo em markdown. O cabeçalho é lido por máquina e o texto explica o que muda na prática.

```yaml
id: RA-REG-003
titulo: Centro universitário precisa de 1/5 do corpo docente em tempo integral e 1/3 de mestres ou doutores
fontes:
  - titulo: Decreto 9.235/2017, art. 16
    url: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2017/decreto/d9235.htm
    tipo: norma
vigente_desde: '2017-12-15'
status: vigente
confianca: alta
conferido_em: '2026-12-21'
```

`vigente_desde` diz quando a regra vale no mundo, e `conferido_em` diz quando alguém abriu a fonte pela última vez. Os status, os níveis de confiança e o que o sistema cobra estão em [Como a base funciona](COMO-FUNCIONA.md).

## Contribuir

O projeto está no começo. Para avisar de um erro ou pedir uma regra, abra uma [issue](https://github.com/oisergiofelix/regras-ensino-superior/issues/new/choose). Pull requests são bem-vindos, inclusive feitos direto pelo navegador: o passo a passo está em [CONTRIBUTING.md](CONTRIBUTING.md). Toda mudança passa por uma verificação automática e só entra com aprovação do mantenedor.

## Estrutura do repositório

```
regras/<tema>/RA-*.md   as regras
normas/                 textos e fichas das normas, a escada e a árvore
temas/                  textos por assunto
assuntos.yaml           do assunto ao artigo de lei
COMO-FUNCIONA.md        as regras do produto
scripts/                verificação, publicação, extração do Planalto e andamento
tests/                  testes dos scripts
docs/imagens/           imagens deste README
```

## Licença

O conteúdo está sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br): pode ser usado e adaptado, inclusive comercialmente, desde que a fonte seja citada. O código em `scripts/` e `tests/` está sob a licença MIT. Detalhes em [LICENSE](LICENSE).

Textos de lei e atos oficiais são de domínio público. Material de terceiros, como convenções coletivas e publicações de associações, aparece resumido com link para o original.

Feito por [Sérgio Felix](https://www.linkedin.com/in/oisergiofelix).
