# Como contribuir

Contribuições entram por pull request. Cada regra nova ou alterada precisa de fonte com link e passar na validação automática.

## Critérios para uma regra entrar

- Trata de gestão acadêmica no ensino superior privado brasileiro.
- Tem pelo menos uma fonte pública com link. Norma ou fonte oficial é o ideal; fonte secundária entra com `confianca: media` ou `baixa`.
- Descreve o que a regra diz, sem opinião sobre ela.
- Não contém dado de nenhuma instituição específica nem dado pessoal.
- Não copia trechos longos de material de terceiros. Resuma com suas palavras e aponte o link.

## Campos do cabeçalho

| campo | obrigatório | formato | descrição |
| --- | --- | --- | --- |
| id | sim | `RA-<TEMA>-<NNN>` | identificador único e permanente; nunca é reaproveitado |
| titulo | sim | texto | a regra em uma frase |
| tema | sim | `regulacao`, `avaliacao`, `docente`, `trabalhista`, `ead` | pasta onde a regra mora |
| enunciado | sim | texto | o que a regra determina, em até três frases |
| fontes | sim | lista | cada item com `titulo`, `url` e `tipo` (`norma`, `oficial` ou `secundaria`) |
| vigente_desde | sim | `'AAAA-MM-DD'` ou `null` | data da norma de origem; `null` quando não foi possível conferir |
| vigente_ate | sim | `'AAAA-MM-DD'` ou `null` | data em que deixou de valer; `null` se segue valendo |
| escopo | sim | objeto | `organizacao`, `uf`, `modalidade` e `nivel`, cada um uma lista |
| status | sim | `vigente`, `em_revisao`, `historica`, `a_confirmar` | situação da regra |
| confianca | sim | `alta`, `media`, `baixa` | quanto a regra foi conferida na fonte |
| conferido_em | sim | `'AAAA-MM-DD'` | última vez que alguém conferiu a fonte |
| relacionadas | não | lista de ids | regras que se afetam |

Valores aceitos em `escopo`:

- `organizacao`: `todas`, `faculdade`, `centro_universitario`, `universidade`
- `uf`: `todas` ou a sigla do estado (`SP`, `MG`...)
- `modalidade`: `todas`, `presencial`, `semipresencial`, `a_distancia`
- `nivel`: `graduacao`, `pos_lato_sensu`

## Corpo do arquivo

Use estas seções, nesta ordem, deixando de fora as que não se aplicam:

- `## O que diz`: a regra explicada.
- `## Detalhes`: números, exceções, prazos.
- `## Na prática`: o que a regra muda para quem opera gestão acadêmica ou constrói produto para ela.
- `## Em aberto`: o que falta conferir.

## Mudança de regra

Quando uma norma muda, a regra antiga não é apagada. Ela recebe `status: historica` e `vigente_ate`, e uma regra nova com outro id é criada e citada em `relacionadas`. Assim quem consultou a base no passado consegue reconstruir o que valia na época.

## Validação

Antes de abrir o pull request, rode:

```
pip install pyyaml
python scripts/validar.py
python scripts/gerar_indice.py
```

O primeiro confere os campos de todas as regras. O segundo atualiza o `regras.json`. A mesma validação roda automaticamente em cada pull request.

## Estilo de escrita

Português do Brasil, frases diretas, sem jargão desnecessário. Escreva para alguém que conhece o setor por cima e precisa entender a regra para tomar uma decisão.
