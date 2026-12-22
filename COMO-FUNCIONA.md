# Como a base funciona

As regras de funcionamento do produto, num lugar só. Cada uma diz quem a garante: **sistema** é o que o `verificar` reprova ou o site gera sozinho; **revisão** depende de quem escreve e de quem aprova.

## O que entra e o que não entra

| nº | regra | quem garante |
| --- | --- | --- |
| 1 | A base trata de gestão acadêmica no ensino superior privado brasileiro, no sistema federal de ensino. O foco é a graduação; o `escopo` de cada regra diz se ela alcança também a pós lato sensu. | revisão |
| 2 | Instituições públicas, sistemas estaduais, pós-graduação stricto sensu e educação básica ficam fora. | revisão |
| 3 | As regras trabalhistas usam a convenção coletiva de São Paulo como referência. | revisão |
| 4 | Não entra dado de instituição, docente ou aluno específico, nem opinião sobre política educacional. | revisão |
| 5 | Material de terceiros é resumido, com link. Texto de lei é de domínio público e entra inteiro. | revisão |

## Uma regra

| nº | regra | quem garante |
| --- | --- | --- |
| 6 | Cada regra é um arquivo em `regras/<tema>/`, com id `RA-<TEMA>-<NNN>` único. | sistema |
| 7 | Tem título, enunciado, texto, escopo, status, confiança, datas, histórico e ao menos uma fonte com link. | sistema |
| 8 | Uma regra não é apagada, e o id e o `criado_em` não mudam. O que deixou de valer vira `historica`, com `vigente_ate`. | sistema |
| 9 | Toda mudança ganha uma linha nova no histórico, e as linhas antigas não mudam. | sistema |
| 10 | Se a norma foi substituída, a regra antiga vira histórica e a nova recebe outro id, ligadas em `relacionadas`. | revisão |
| 11 | Confiança `alta` exige fonte do tipo `norma` ou `oficial`. | sistema |
| 12 | Peso de avaliação, regra trabalhista e prazo legal só têm confiança `alta` se o texto da norma foi aberto e citado. | revisão |
| 13 | O que não foi conferido vai para a seção "Em aberto" da regra, sem suposição. | revisão |

## Status e confiança

| status | significado |
| --- | --- |
| vigente | a fonte está em vigor na data de `conferido_em` |
| em_revisao | a norma está sendo alterada; a regra pode mudar |
| historica | a regra deixou de valer, mas fica registrada para consulta |
| a_confirmar | a regra veio de fonte secundária e ainda não foi conferida na norma |

| confiança | significado |
| --- | --- |
| alta | conferida no texto da norma ou em fonte oficial |
| media | conferida em fonte secundária confiável: associação do setor, escritório de advocacia, imprensa especializada |
| baixa | indício, ainda sem fonte que sustente bem |

## Uma norma

| nº | regra | quem garante |
| --- | --- | --- |
| 14 | Toda norma tem uma ficha em `normas/` e diz de qual norma vem. Só a Constituição não tem origem. | sistema |
| 15 | Norma sem texto no projeto é `planejada`: cita-se o link oficial, não o conteúdo. | revisão |
| 16 | Norma com texto tem data de conferência, link oficial e artigos marcados (ou conteúdo extraído, se não tiver artigos). | sistema |
| 17 | A árvore em `normas/ARVORE.md` é gerada e precisa estar em dia. | sistema |

## Para a busca continuar leve

| nº | regra | quem garante |
| --- | --- | --- |
| 18 | O `llms.txt` é um mapa. Listas ficam nos índices, e passar de 8 mil caracteres reprova. | sistema |
| 19 | Página de índice tem no máximo 20 mil caracteres; a que passaria disso é dividida. | sistema |
| 20 | Toda norma com artigos aparece em ao menos um assunto de `assuntos.yaml`. | sistema |
| 21 | Um assunto casa com ao menos um artigo e com no máximo 12 de cada norma. | sistema |
| 22 | O assunto leva ao artigo principal da pergunta, com as palavras do texto oficial. | revisão |
| 23 | Um link para artigo, numa regra ou num tema, abre só o artigo no site. | sistema |
| 24 | O histórico de um artigo fica em página separada da do texto vigente. | sistema |
| 25 | As páginas geradas não têm link quebrado. | sistema |

## Como uma mudança entra

| nº | regra | quem garante |
| --- | --- | --- |
| 26 | Toda mudança entra por pull request, com a verificação sem erros. | sistema |
| 27 | O mantenedor aprova antes do merge. | revisão |
| 28 | Uma tarefa por pull request, reservada antes em rascunho quando há agentes em paralelo. | revisão |
| 29 | Ainda não há revisão periódica agendada: a estrutura de revisão está [a fazer](ROADMAP.md#a-fazer). | revisão |

## Onde está o detalhe

- [CONTRIBUTING.md](CONTRIBUTING.md): como escrever uma regra, os campos, o histórico e como extrair uma norma.
- [AGENTS.md](AGENTS.md): como um agente consulta, revisa e trabalha em paralelo.
- [normas/README.md](normas/README.md): a escada de normas.
