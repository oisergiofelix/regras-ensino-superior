# Como contribuir

Qualquer pessoa pode propor uma mudança por pull request. Toda proposta passa por uma verificação automática e só entra depois da aprovação do mantenedor.

Se você não quer editar arquivos, abra uma [issue](https://github.com/oisergiofelix/regras-ensino-superior/issues/new/choose) com a correção ou a regra nova e a fonte.

## Pelo navegador, sem instalar nada

1. Abra o arquivo da regra em `regras/` e clique no lápis para editar. O GitHub cria uma cópia do repositório na sua conta.
2. Faça a mudança no texto ou nos campos.
3. Adicione uma linha no topo do `historico` e ajuste as datas (veja abaixo).
4. Clique em "Propose changes" e depois em "Create pull request".
5. Espere a verificação. Se ela apontar erro, a mensagem diz o que corrigir. Edite o mesmo arquivo de novo no seu pull request.

Para uma regra nova, copie `regras/_modelo.md` para a pasta do tema com o nome `RA-<TEMA>-<NNN>-descricao-curta.md`, usando o próximo número livre do tema.

## O histórico e as datas

Cada regra guarda o próprio histórico no cabeçalho, da linha mais recente para a mais antiga. As linhas antigas nunca são alteradas nem apagadas.

```yaml
criado_em: '2026-12-21'
atualizado_em: '2027-03-10'
conferido_em: '2027-03-10'
historico:
  - data: '2027-03-10'
    tipo: alteracao
    descricao: Percentual atualizado pela convenção coletiva 2027.
  - data: '2026-12-21'
    tipo: criacao
    descricao: Regra criada na V1 a partir das fontes listadas.
```

| tipo | quando usar | atualiza `atualizado_em` | atualiza `conferido_em` |
| --- | --- | --- | --- |
| criacao | a regra entrou na base; é sempre a última linha | sim | sim |
| alteracao | mudou o sentido: enunciado, fonte, escopo, status, vigência, confiança | sim | sim |
| texto | só a redação mudou, sem mudar o sentido | sim | não |
| conferencia | a fonte foi aberta e a regra continua certa | não | sim |

`criado_em` é a data da linha `criacao` e nunca muda. `atualizado_em` e `conferido_em` são a data da linha mais recente que conta para cada um, conforme a tabela. A verificação confere essas datas e diz o valor certo quando estiverem erradas.

## O que a verificação confere

Em todas as regras:

- campos obrigatórios presentes e com valores aceitos;
- id no padrão do tema e igual ao início do nome do arquivo, sem repetição;
- ao menos uma fonte com link; confiança alta só com fonte do tipo `norma` ou `oficial`;
- regra `historica` com `vigente_ate` preenchido;
- histórico em ordem, sem datas no futuro, com uma única linha `criacao` no fim, e datas do cabeçalho batendo com ele;
- `relacionadas` apontando para ids que existem.

No que o pull request muda:

- regras não podem ser apagadas; as que deixaram de valer viram `historica`;
- o id e o `criado_em` de uma regra não mudam;
- linhas antigas do histórico não mudam;
- toda mudança tem uma linha nova no histórico, do tipo certo;
- linha nova não pode ter data anterior à última existente.

O resultado aparece na aba Checks do pull request, com uma tabela do que mudou em cada regra.

## Critérios para uma regra entrar

- Trata de gestão acadêmica no ensino superior privado brasileiro.
- Tem fonte pública com link. Norma ou fonte oficial é o ideal; fonte secundária entra com confiança `media` ou `baixa`.
- Descreve a regra sem opinião sobre ela.
- Não tem dado de nenhuma instituição específica nem dado pessoal.
- Não copia trechos longos de material de terceiros. Resuma e aponte o link.

## Quando uma norma muda

Se a regra continua a mesma e só mudou um detalhe, altere a regra e registre `alteracao` no histórico. Se a norma foi substituída por outra, marque a regra antiga como `historica` com `vigente_ate`, crie uma regra nova com outro id e ligue as duas em `relacionadas`.

## Campos do cabeçalho

| campo | formato | descrição |
| --- | --- | --- |
| id | `RA-<TEMA>-<NNN>` | identificador permanente, nunca reaproveitado |
| titulo | texto | a regra em uma frase |
| tema | `regulacao`, `avaliacao`, `docente`, `trabalhista`, `ead` | pasta onde a regra mora |
| enunciado | texto | o que a regra determina, em até três frases |
| fontes | lista | cada item com `titulo`, `url` e `tipo` (`norma`, `oficial`, `secundaria`) |
| vigente_desde | `'AAAA-MM-DD'` ou `null` | data da norma de origem |
| vigente_ate | `'AAAA-MM-DD'` ou `null` | data em que deixou de valer |
| escopo | objeto | `organizacao`, `uf`, `modalidade` e `nivel`, cada um uma lista |
| status | `vigente`, `em_revisao`, `historica`, `a_confirmar` | situação da regra |
| confianca | `alta`, `media`, `baixa` | quanto a regra foi conferida na fonte |
| relacionadas | lista de ids | regras que se afetam |
| criado_em, atualizado_em, conferido_em | `'AAAA-MM-DD'` | derivadas do histórico |
| historico | lista | linhas com `data`, `tipo` e `descricao` |

Valores aceitos em `escopo`: `organizacao` em `todas`, `faculdade`, `centro_universitario`, `universidade`; `uf` em `todas` ou a sigla do estado; `modalidade` em `todas`, `presencial`, `semipresencial`, `a_distancia`; `nivel` em `graduacao`, `pos_lato_sensu`.

## Normas e árvore em normas/

Cada norma tem um arquivo em `normas/`, numa pasta pelo tipo, com o id no nome (veja `normas/README.md`). Pode ser só o cabeçalho e uma descrição curta, quando a norma está planejada, ou o texto, quando foi extraída. O cabeçalho é assim:

```yaml
---
id: LEI-10861-2004
titulo: Lei 10.861/2004, Sistema Nacional de Avaliação da Educação Superior
apelido: Lei do Sinaes
tipo: lei
emissor: Congresso Nacional
ramo: educacao
data: '2004-04-14'
publicado_em: '2004-04-15'
territorio:
  uf: [todas]
fundamento:
  - norma: LEI-9394-1996
    artigos: [art-9]
situacao: vigente
vigente_ate: null
substituida_por: null
extracao: planejada
url_oficial: https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.861.htm
conferido_em: '2026-12-21'
historico: null
---
```

- `tipo` define a pasta e o degrau: constituicao, lei_complementar, lei, decreto_lei, decreto, resolucao, parecer, portaria, instrumento, nota_tecnica ou convencao_coletiva.
- `ramo` é um de educacao, trabalho, acesso_financiamento, consumidor ou gerais.
- `fundamento` diz de qual norma esta vem, com os artigos quando a própria norma os cita. Tire isso do preâmbulo ou do primeiro artigo da norma; quando ela não cita, deixe `artigos: []`. O primeiro item define onde a norma aparece na árvore.
- `extracao` é planejada, trecho ou completa. Norma extraída precisa de `url_oficial`, `conferido_em` e artigos marcados.
- `conferido_em` fica null enquanto a norma não foi aberta na fonte oficial. Nesse caso, use `outras_urls` para o link que as regras citam.
- `territorio` leva `uf: [todas]` ou a lista de estados; uma convenção de município acrescenta `municipios`.

Antes de cada artigo extraído vai uma âncora, como `<a id="art-47"></a>`, numa linha própria. Quando uma regra cita a norma pelo `url_oficial` ou por um link de `outras_urls`, o site liga a regra à norma; se o título da fonte diz o artigo (por exemplo "Lei 9.394/1996 (LDB), art. 52") e a norma tem texto, a ligação é com o artigo.

Depois de mexer em qualquer cabeçalho, rode `python scripts/regras.py arvore` para regerar `normas/ARVORE.md`. A verificação acusa erro se a árvore ficar desatualizada.

## No seu computador

```
pip install -r requirements-dev.txt
python -m pytest -q
python scripts/regras.py verificar --base origin/main
```

O último comando roda a mesma verificação do pull request e mostra a tabela do que mudou.
