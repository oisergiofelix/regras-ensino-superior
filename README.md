# Regras Abertas do Ensino Superior

Base pública e estruturada das regras que governam a gestão acadêmica no ensino superior privado brasileiro: regulação e avaliação do MEC e do INEP, exigências sobre o corpo docente, regras trabalhistas do professor, planejamento da oferta e seleção de docentes.

Cada regra é um arquivo em markdown com fonte, vigência, escopo e histórico próprio. Pessoas e sistemas conseguem consultar, citar e verificar o que vale hoje, desde quando e quando foi conferido pela última vez.

Serve para quem constrói produto para instituições de ensino, para quem opera coordenação de curso, planejamento acadêmico ou recrutamento docente, e para agentes de IA que precisam responder com base na norma, não na memória.

Para entender de onde vêm as regras, comece por [normas/](normas/README.md): ela mostra a escada que vai da Constituição aos documentos do INEP e traz o texto das normas, inteiro ou em trecho, como a LDB completa, com o histórico de cada artigo desde 1996. A [árvore de normas](normas/ARVORE.md) põe cada norma embaixo da norma de onde vem e serve de roteiro do que falta extrair.

Não é parecer jurídico e não substitui a leitura da norma. Também não traz opinião sobre política educacional nem dados de nenhuma instituição específica.

## Escopo

- Instituições privadas de ensino superior do sistema federal de ensino: faculdades, centros universitários e universidades particulares.
- Cursos de graduação, nos formatos presencial, semipresencial e a distância.
- Regras trabalhistas tomadas da convenção coletiva de São Paulo como referência. Outros estados entram em versões seguintes.

Fora do escopo por enquanto: instituições públicas, sistemas estaduais de ensino, pós-graduação stricto sensu e educação básica.

## Como consultar

| quero | onde |
| --- | --- |
| entender de onde vêm as regras | [normas/](normas/README.md), começando pela escada de normas, e a [árvore de normas](normas/ARVORE.md) |
| ler o texto de uma norma | [normas/](normas/README.md), uma pasta por tipo de norma, com o histórico ao lado quando houver |
| ler sobre um assunto | [temas/](temas/), na ordem numérica |
| achar uma regra | [regras/](regras/), uma pasta por tema |
| consultar com um agente de IA | [llms.txt](https://oisergiofelix.github.io/regras-ensino-superior/llms.txt), o ponto de entrada para agentes |
| consumir as regras por sistema | [regras.json](https://oisergiofelix.github.io/regras-ensino-superior/regras.json) |
| consumir as leis artigo por artigo | [normas.json](https://oisergiofelix.github.io/regras-ensino-superior/normas.json) ou a página de cada artigo, como [LDB, art. 47](https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/art-47.md) |
| explorar as normas por ramo e acompanhar o que falta documentar | [Árvore visual](https://oisergiofelix.github.io/regras-ensino-superior/arvore.html) |
| ver a árvore de normas por sistema | [arvore.json](https://oisergiofelix.github.io/regras-ensino-superior/arvore.json) |
| ver o que mudou e quando | [historico.json](https://oisergiofelix.github.io/regras-ensino-superior/historico.json) ou o histórico de cada regra |
| entender um termo | [glossario.md](glossario.md) |
| ver todas as fontes | [fontes.md](fontes.md) |

O site do projeto, em https://oisergiofelix.github.io/regras-ensino-superior, é gerado a cada mudança aprovada. Ele publica os índices em JSON, o llms.txt, uma página por artigo de lei e todos os textos em markdown, nos mesmos caminhos do repositório. O repositório guarda só o markdown, que é a fonte de verdade.

## Uma regra por dentro

```yaml
---
id: RA-REG-003
titulo: Centro universitário precisa de 1/5 do corpo docente em tempo integral e 1/3 de mestres ou doutores
tema: regulacao
enunciado: >-
  Para ser credenciada ou recredenciada como centro universitário, a instituição privada
  precisa ter ao menos um quinto do corpo docente em tempo integral e ao menos um terço
  com mestrado ou doutorado.
fontes:
  - titulo: Decreto 9.235/2017, art. 16
    url: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2017/decreto/d9235.htm
    tipo: norma
vigente_desde: '2017-12-15'      # data da norma de origem
vigente_ate: null                # preenchido quando a regra deixa de valer
escopo:
  organizacao: [centro_universitario]
  uf: [todas]
  modalidade: [todas]
  nivel: [graduacao]
status: vigente
confianca: alta
relacionadas: [RA-REG-002, RA-DOC-001]
criado_em: '2026-12-21'          # quando a regra entrou na base
atualizado_em: '2026-12-21'      # última mudança no conteúdo
conferido_em: '2026-12-21'       # última vez que a fonte foi aberta
historico:
  - data: '2026-12-21'
    tipo: criacao
    descricao: Regra criada na V1 a partir das fontes listadas.
---
```

Abaixo do cabeçalho vem a explicação: o que diz, detalhes, o que muda na prática e o que está em aberto.

## Datas

Há dois grupos de data, e eles não se confundem. `vigente_desde` e `vigente_ate` dizem quando a regra vale no mundo. `criado_em`, `atualizado_em` e `conferido_em` dizem quando a regra entrou aqui, quando mudou e quando alguém abriu a fonte pela última vez.

As datas da base saem do `historico` de cada regra, que guarda todas as mudanças da mais recente para a mais antiga e nunca perde linhas. A verificação automática confere se as três datas batem com ele. A tabela completa está em [CONTRIBUTING.md](CONTRIBUTING.md#o-histórico-e-as-datas).

## Status e confiança

| status | significado |
| --- | --- |
| vigente | a fonte está em vigor na data de `conferido_em` |
| em_revisao | a norma está sendo alterada; a regra pode mudar |
| historica | a regra deixou de valer, mas fica registrada para consulta |
| a_confirmar | a regra veio de fonte secundária e ainda não foi conferida na norma |

| confianca | significado |
| --- | --- |
| alta | conferida no texto da norma ou em fonte oficial |
| media | conferida em fonte secundária confiável: associação do setor, escritório de advocacia, imprensa especializada |
| baixa | indício, ainda sem fonte que sustente bem |

## Contribuir

Pull requests são bem-vindos, inclusive feitos direto pelo navegador. Toda mudança passa por uma verificação automática, que lista o que mudou em cada regra e barra o que quebra as regras da base, e só entra com aprovação do mantenedor. O passo a passo está em [CONTRIBUTING.md](CONTRIBUTING.md). Para só avisar de um erro, abra uma [issue](https://github.com/oisergiofelix/regras-ensino-superior/issues/new/choose).

## A fazer

- **Revisão e atualização da base.** Ainda não há rotina automática. Falta montar uma estrutura mais robusta do que uma conferência semanal: acompanhar as fontes, detectar norma nova ou alterada, apontar as regras afetadas e registrar cada conferência. Enquanto isso, a conferência é feita sob demanda, pelo passo a passo do [AGENTS.md](AGENTS.md).

- **Diretrizes Curriculares Nacionais.** As DCNs de cada curso ainda não estão na árvore.

As normas e os pontos de regra que faltam estão na [árvore de normas](normas/ARVORE.md).

## Estrutura do repositório

```
regras/<tema>/RA-*.md   as regras
regras/_modelo.md       modelo para regra nova
normas/                 textos e fichas das normas, a escada e a árvore
temas/                  textos por assunto
glossario.md, fontes.md
scripts/regras.py       verificação, árvore e publicação
scripts/planalto.py     extração de texto e histórico do Planalto
scripts/andamento.py    issue e página com o andamento das extrações
tests/                  testes dos scripts
.github/                verificação, publicação, modelos de issue e pull request
```

## Licença

O conteúdo está sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br): pode ser usado e adaptado, inclusive comercialmente, desde que a fonte seja citada. O código em `scripts/` e `tests/` está sob a licença MIT. Detalhes em [LICENSE](LICENSE).

Textos de lei e atos oficiais são citados por serem de domínio público. Material de terceiros, como convenções coletivas e publicações de associações, aparece resumido com link para o original.
