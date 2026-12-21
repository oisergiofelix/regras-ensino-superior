# Instruções para agentes

Este arquivo orienta agentes de IA que consultam a base ou fazem a revisão periódica.

## Consulta

- O índice com todas as regras está em https://oisergiofelix.github.io/regras-ensino-superior/regras.json e o histórico de mudanças em https://oisergiofelix.github.io/regras-ensino-superior/historico.json. Abra o arquivo da regra (campo `arquivo`) para o texto completo.
- Responda citando o `id` da regra e a fonte original. Se a regra tem `confianca: media` ou `baixa`, diga isso na resposta.
- Confira `status`, `vigente_ate` e `conferido_em` antes de afirmar que algo vale hoje. Uma regra `historica` descreve o passado.
- Se a pergunta cai fora do escopo (instituições públicas, sistemas estaduais, stricto sensu), diga que a base não cobre o assunto.
- Não preencha lacunas com memória. Se a base não tem a resposta, diga que não tem.
- Para a base legal de uma regra, use `normas/`: a escada de normas em `normas/README.md`, o trecho da Constituição sobre educação e a LDB vigente, com o histórico de cada artigo desde 1996 em `normas/02-ldb-historico.md`.

## Validação de produto ou de funcionalidade

Quando o pedido for checar uma especificação contra a base:

1. Liste as regras cujo `escopo` se aplica ao caso (tipo de instituição, estado, modalidade).
2. Para cada uma, diga se a especificação atende, contraria ou ignora a regra, citando o trecho da especificação.
3. Separe o que é regra de norma (`tipo: norma` ou `oficial`) do que é prática de mercado descrita nos temas.
4. Termine com as regras que a especificação deveria considerar e não considera.

## Revisão periódica

A revisão roda uma vez por semana e termina sempre em pull request num branch próprio. Nunca grave direto no `main`.

1. Para cada regra com `status` `vigente`, `em_revisao` ou `a_confirmar`, abra as URLs em `fontes` e confira se o texto ainda sustenta o `enunciado`.
2. Procure normas novas do MEC, INEP, CNE e CONAES que afetem os temas da base, e atualizações das fontes secundárias citadas.
3. Registre cada regra conferida com uma linha `conferencia` no histórico. Mudanças de sentido entram como `alteracao`. Siga [CONTRIBUTING.md](CONTRIBUTING.md).
4. Rode `python scripts/regras.py verificar --base origin/main` e só abra o pull request sem erros.
5. Descreva no pull request, em português, o que mudou, por quê e com qual fonte. Liste à parte o que não conseguiu conferir.
6. Mudanças em pesos de avaliação, regras trabalhistas e prazos legais só sobem com `confianca: alta` se o texto da norma foi aberto e citado.

## O que nunca entra

- Dados de instituições específicas, de seus docentes ou alunos.
- Opinião sobre política educacional.
- Texto longo copiado de fonte protegida por direito autoral.
