# Instruções para agentes

Este arquivo orienta agentes de IA que consultam a base ou fazem a revisão periódica.

## Consulta

- Leia `regras.json` para encontrar regras por tema, escopo ou status. Abra o arquivo da regra para o texto completo.
- Responda citando o `id` da regra e a fonte original. Se a regra tem `confianca: media` ou `baixa`, diga isso na resposta.
- Confira `status` e `vigente_ate` antes de afirmar que algo vale hoje. Uma regra `historica` descreve o passado.
- Se a pergunta cai fora do escopo da V1 (instituições públicas, sistemas estaduais, stricto sensu), diga que a base não cobre o assunto.
- Não preencha lacunas com memória. Se a base não tem a resposta, diga que não tem.

## Validação de produto ou de funcionalidade

Quando o pedido for checar uma especificação contra a base:

1. Liste as regras cujo `escopo` se aplica ao caso (tipo de instituição, estado, modalidade).
2. Para cada uma, diga se a especificação atende, contraria ou ignora a regra, citando o trecho da especificação.
3. Separe o que é regra de norma (`tipo: norma` ou `oficial`) do que é prática de mercado descrita nos temas.
4. Termine com as regras que a especificação deveria considerar e não considera.

## Revisão periódica

A revisão roda uma vez por semana e termina sempre em pull request. Nunca grave direto no branch principal.

1. Para cada regra com `status: vigente` ou `em_revisao`, abra as URLs em `fontes` e confira se o texto ainda sustenta o `enunciado`.
2. Procure normas novas do MEC, INEP, CNE e CONAES que afetem os temas da base, e atualizações das fontes secundárias citadas.
3. Para cada mudança, siga a regra de [CONTRIBUTING.md](CONTRIBUTING.md): regra alterada vira `historica` e ganha sucessora com novo id.
4. Atualize `conferido_em` apenas nas regras que foram de fato conferidas.
5. Rode `python scripts/validar.py` e `python scripts/gerar_indice.py`.
6. Abra o pull request com um resumo em português: o que mudou, por quê e com qual fonte. Liste à parte o que não conseguiu conferir (página fora do ar, norma sem texto disponível).
7. Mudanças em pesos de avaliação, regras trabalhistas e prazos legais nunca sobem com `confianca: alta` sem o texto da norma aberto e citado.

## O que nunca entra

- Dados de instituições específicas, de seus docentes ou alunos.
- Opinião sobre política educacional.
- Texto longo copiado de fonte protegida por direito autoral.
