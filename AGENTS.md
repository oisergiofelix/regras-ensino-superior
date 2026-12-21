# Instruções para agentes

Este arquivo orienta agentes de IA que consultam a base ou fazem a revisão periódica.

## Consulta

- Quem chega pelo site começa por https://oisergiofelix.github.io/regras-ensino-superior/llms.txt, que resume a base e lista tudo o que está publicado.
- O índice das regras está em https://oisergiofelix.github.io/regras-ensino-superior/regras.json. Cada regra traz o cabeçalho, o `corpo` em markdown, a `url` do arquivo completo e a `base_legal`, com os artigos de lei que ela cita. As mudanças nas regras estão em https://oisergiofelix.github.io/regras-ensino-superior/historico.json.
- A base legal está em https://oisergiofelix.github.io/regras-ensino-superior/normas.json, artigo por artigo, com o texto vigente, o histórico e as regras que citam cada artigo. Para ler um artigo só, abra a página dele, como https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/art-47.md. A escada em `normas/README.md` mostra de onde vem cada regra, e a árvore em https://oisergiofelix.github.io/regras-ensino-superior/arvore.json liga cada norma à norma e ao artigo de onde ela vem. Uma norma com `extracao: planejada` ainda não tem texto no projeto: cite o link oficial dela e não o conteúdo.
- Responda citando o `id` da regra e a fonte original. Ao citar lei, cite o artigo. Se a regra tem `confianca: media` ou `baixa`, diga isso na resposta.
- Confira `status`, `vigente_ate` e `conferido_em` antes de afirmar que algo vale hoje. Uma regra `historica` descreve o passado.
- Se a pergunta cai fora do escopo (instituições públicas, sistemas estaduais, stricto sensu), diga que a base não cobre o assunto.
- Não preencha lacunas com memória. Se a base não tem a resposta, diga que não tem.

## Validação de produto ou de funcionalidade

Quando o pedido for checar uma especificação contra a base:

1. Liste as regras cujo `escopo` se aplica ao caso (tipo de instituição, estado, modalidade).
2. Para cada uma, diga se a especificação atende, contraria ou ignora a regra, citando o trecho da especificação.
3. Separe o que é regra de norma (`tipo: norma` ou `oficial`) do que é prática de mercado descrita nos temas.
4. Termine com as regras que a especificação deveria considerar e não considera.

## Revisão periódica

A revisão roda uma vez por semana e termina sempre em pull request num branch próprio. Nunca grave direto no `main`.

1. Para cada regra com `status` `vigente`, `em_revisao` ou `a_confirmar`, abra as URLs em `fontes` e confira se o texto ainda sustenta o `enunciado`.
2. Procure normas novas do MEC, INEP, CNE e CONAES que afetem os temas da base, e atualizações das fontes secundárias citadas. Norma nova entra na árvore como `planejada`, com o `fundamento` tirado do próprio texto dela, e `python scripts/regras.py arvore` regera `normas/ARVORE.md`.
3. Registre cada regra conferida com uma linha `conferencia` no histórico. Mudanças de sentido entram como `alteracao`. Siga [CONTRIBUTING.md](CONTRIBUTING.md).
4. Rode `python scripts/regras.py verificar --base origin/main` e só abra o pull request sem erros.
5. Descreva no pull request, em português, o que mudou, por quê e com qual fonte. Liste à parte o que não conseguiu conferir.
6. Mudanças em pesos de avaliação, regras trabalhistas e prazos legais só sobem com `confianca: alta` se o texto da norma foi aberto e citado.

## O que nunca entra

- Dados de instituições específicas, de seus docentes ou alunos.
- Opinião sobre política educacional.
- Texto longo copiado de fonte protegida por direito autoral.
