# Regras Abertas do Ensino Superior

Base pública e estruturada das regras que governam a gestão acadêmica no ensino superior privado brasileiro: regulação e avaliação do MEC e do INEP, exigências sobre o corpo docente, regras trabalhistas do professor, planejamento da oferta e seleção de docentes.

Cada regra é um arquivo em markdown com fonte, vigência e escopo. Assim, pessoas e sistemas conseguem consultar, citar e verificar o que vale hoje e desde quando. A base é revisada contra as fontes oficiais, e cada mudança fica registrada no histórico do repositório e no [CHANGELOG](CHANGELOG.md).

Serve para quem constrói produto para instituições de ensino, para quem opera coordenação de curso, planejamento acadêmico ou recrutamento docente, e para agentes de IA que precisam responder com base na norma, não na memória.

Não é parecer jurídico e não substitui a leitura da norma. Também não traz opinião sobre política educacional nem dados de nenhuma instituição específica.

## Escopo da V1

- Instituições privadas de ensino superior do sistema federal de ensino (faculdades, centros universitários e universidades particulares).
- Cursos de graduação, nos formatos presencial, semipresencial e a distância.
- Regras trabalhistas tomadas da convenção coletiva de São Paulo como referência. Outros estados entram em versões seguintes.

Fora da V1: instituições públicas, sistemas estaduais de ensino, pós-graduação stricto sensu (regras da CAPES) e educação básica.

## Como está organizado

```
regras/          uma regra por arquivo, com campos fixos no cabeçalho
  regulacao/     credenciamento, tipos de instituição, extensão
  avaliacao/     Sinaes, instrumentos do INEP, CPC, NDE
  docente/       titulação e regime de trabalho
  trabalhista/   convenção coletiva do professor
  ead/           novo marco da educação a distância
temas/           explicação por assunto, apontando para as regras
glossario.md     termos e siglas
fontes.md        todas as fontes citadas
regras.json      índice das regras para leitura por sistemas (gerado)
scripts/         validação e geração do índice
AGENTS.md        instruções para agentes que consultam ou revisam a base
```

Quem está começando pode ler os [temas](temas/) na ordem numérica. Quem precisa de uma regra específica vai direto em [regras/](regras/) ou no [regras.json](regras.json).

## Formato de uma regra

```yaml
---
id: RA-REG-003
titulo: Centro universitário precisa de 1/5 do corpo docente em tempo integral
tema: regulacao
enunciado: >-
  Para ser credenciado ou recredenciado como centro universitário, a instituição
  privada precisa ter ao menos um quinto do corpo docente em tempo integral.
fontes:
  - titulo: Decreto 9.235/2017, art. 16
    url: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2017/decreto/d9235.htm
    tipo: norma
vigente_desde: '2017-12-15'
vigente_ate: null
escopo:
  organizacao: [centro_universitario]
  uf: [todas]
  modalidade: [todas]
  nivel: [graduacao]
status: vigente
confianca: alta
conferido_em: '2026-12-21'
relacionadas: [RA-DOC-001]
---
```

Os campos estão descritos em [CONTRIBUTING.md](CONTRIBUTING.md). O corpo do arquivo explica a regra, os detalhes e o que ela implica na prática.

## Como consultar

- Pela interface do GitHub, navegando em `regras/` e `temas/`.
- Por sistemas e agentes, lendo o [regras.json](regras.json) pela URL bruta do arquivo ou clonando o repositório.
- Para saber se uma regra está valendo, veja os campos `status`, `vigente_ate` e `conferido_em`.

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
| media | conferida em fonte secundária confiável (associação do setor, escritório de advocacia, imprensa especializada) |
| baixa | indício, ainda sem fonte que sustente bem |

## Revisão periódica

A base é revisada toda semana. A revisão confere as fontes de cada regra, procura normas novas e abre um pull request com as mudanças propostas. Nada entra sem aprovação. O procedimento está em [AGENTS.md](AGENTS.md).

## Licença

O conteúdo está sob [Creative Commons Atribuição 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.pt-br): pode ser usado e adaptado, inclusive comercialmente, desde que a fonte seja citada. Os scripts em `scripts/` estão sob a licença MIT. Detalhes em [LICENSE](LICENSE).

Textos de lei e atos oficiais são citados por serem de domínio público. Material de terceiros, como convenções coletivas e publicações de associações, aparece resumido com link para o original.
