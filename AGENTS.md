# Instruções para agentes

Este arquivo orienta agentes de IA que consultam a base, revisam as regras ou trabalham nela em paralelo.

## Consulta

- Quem chega pelo site começa por https://oisergiofelix.github.io/regras-ensino-superior/llms.txt, que resume a base e lista as regras e as normas com texto.
- Leia só o que a pergunta pede. Para uma regra, ache o título na lista do llms.txt e abra a página dela. Cada regra traz fontes, vigência, escopo e status.
- Para o texto de uma lei, abra o índice de artigos da norma, como https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/indice.md, ou o índice de termos, como https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/termos.md, e depois o artigo, como https://oisergiofelix.github.io/regras-ensino-superior/normas/LEI-9394-1996/art-47.md.
- Para carregar a base num sistema: https://oisergiofelix.github.io/regras-ensino-superior/indice.json (regras sem o corpo), https://oisergiofelix.github.io/regras-ensino-superior/regras.json (regras completas, com `base_legal`), https://oisergiofelix.github.io/regras-ensino-superior/normas.json (catálogo das normas; o texto artigo por artigo está no `url_dados` de cada uma) e https://oisergiofelix.github.io/regras-ensino-superior/historico.json (mudanças nas regras). São arquivos grandes: não os abra para responder uma pergunta.
- A escada em `normas/README.md` mostra de onde vem cada regra, e a árvore em https://oisergiofelix.github.io/regras-ensino-superior/arvore.json liga cada norma à norma e ao artigo de onde ela vem. Uma norma com `extracao: planejada` ainda não tem texto no projeto: cite o link oficial dela e não o conteúdo.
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

## Revisão e atualização

Ainda não há revisão agendada: a estrutura de revisão e atualização é um item [a fazer](ROADMAP.md#a-fazer). Quando o mantenedor pedir uma revisão, ela termina sempre em pull request num branch próprio. Nunca grave direto no `main`.

1. Para cada regra com `status` `vigente`, `em_revisao` ou `a_confirmar`, abra as URLs em `fontes` e confira se o texto ainda sustenta o `enunciado`.
2. Procure normas novas do MEC, INEP, CNE e CONAES que afetem os temas da base, e atualizações das fontes secundárias citadas. Norma nova entra na árvore como `planejada`, com o `fundamento` tirado do próprio texto dela (numa ficha sem `conferido_em`, o vínculo é provisório e deve ser conferido na extração), e `python scripts/regras.py arvore` regera `normas/ARVORE.md`.
3. Registre cada regra conferida com uma linha `conferencia` no histórico. Mudanças de sentido entram como `alteracao`. Siga [CONTRIBUTING.md](CONTRIBUTING.md).
4. Rode `python scripts/regras.py verificar --base origin/main` e só abra o pull request sem erros.
5. Descreva no pull request, em português, o que mudou, por quê e com qual fonte. Liste à parte o que não conseguiu conferir.
6. Mudanças em pesos de avaliação, regras trabalhistas e prazos legais só sobem com `confianca: alta` se o texto da norma foi aberto e citado.

## Trabalho em paralelo entre agentes

Mais de um agente trabalha na base ao mesmo tempo: hoje, o Codex e duas contas do Claude Code. O pull request aberto é o único registro do que cada um está fazendo. Não existe outro quadro, planilha ou arquivo de controle. A issue fixada [Quem está fazendo o quê](https://github.com/oisergiofelix/regras-ensino-superior/issues/19) mostra esse registro na árvore de normas, com o logo do agente ao lado de cada norma, e se atualiza sozinha a cada meia hora e a cada merge. Para ver o estado exato, use o comando do item 2.

1. **Cada agente tem um prefixo de branch**: `codex/`, `claude/` e `claude-pessoal/`. Um agente novo escolhe o seu e o acrescenta aqui no primeiro pull request.
2. **Antes de começar, veja o que está em andamento.** Liste os pull requests abertos com os arquivos de cada um:

   ```
   gh pr list --state open --json number,headRefName,files --jq '.[] | "#\(.number) \(.headRefName): \([.files[].path] | join(", "))"'
   ```

   Procure também pelo id da norma ou da regra: `gh pr list --state open --search "LEI-11096-2005"`. Se outro pull request aberto já mexe no mesmo id ou no mesmo arquivo, escolha outra tarefa ou pergunte ao mantenedor. Não faça a mesma coisa em paralelo para comparar depois.
3. **Reserve antes de trabalhar.** Crie o branch a partir do `origin/main` atualizado e abra o pull request em rascunho logo no começo, mesmo sem conteúdo (`git commit --allow-empty -m "Reserva: <tarefa>"`). O corpo começa assim:

   ```
   Agente: codex | claude | claude-pessoal
   Mexe em: LEI-11096-2005, RA-REG-002, scripts/planalto.py
   ```

   Em `Mexe em`, liste os ids das normas e regras e os arquivos fora de `normas/` e `regras/` que pretende alterar. Se o escopo crescer, atualize a linha antes de mexer no que é novo.
4. **Uma tarefa por pull request**: uma norma, uma regra ou uma mudança de ferramenta.
5. **Arquivos compartilhados têm um dono por vez.** Em `scripts/`, `tests/`, `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, `fontes.md`, `regras/_modelo.md` e `.github/`, só um pull request aberto mexe em cada arquivo. Se precisar de um que já está em outro pull request, espere o merge ou combine no pull request dele.
6. **`normas/ARVORE.md` é gerado.** Em conflito, não resolva à mão: atualize o branch com o `main` e rode `python scripts/regras.py arvore`.
7. **Cada agente na própria pasta.** Trabalhe num worktree ou clone seu. Nunca troque o branch nem grave numa pasta que outro agente pode estar usando.
8. **Ao terminar**, atualize o branch com o `main`, rode a verificação de novo e tire o rascunho (`gh pr ready`). **Ao desistir**, feche o pull request com um comentário dizendo o que ficou pronto. Um rascunho sem commit novo há 7 dias pode ser assumido por outro agente, depois de um comentário no pull request.

## O que nunca entra

- Dados de instituições específicas, de seus docentes ou alunos.
- Opinião sobre política educacional.
- Texto longo copiado de fonte protegida por direito autoral.
