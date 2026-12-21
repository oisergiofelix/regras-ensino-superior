# De onde vêm as regras

Este é o ponto de partida da base. Toda regra do ensino superior privado vem de uma norma, e as normas formam uma escada: cada degrau só existe porque o de cima autoriza, e nenhum pode contrariar o de cima. Quando duas normas se chocam, vale a que está mais alta.

A escada começa na Constituição e desce até os documentos do INEP. As convenções coletivas ficam ao lado, porque vêm do direito do trabalho e não do MEC.

```
1. Constituição Federal (1988)
   diz que o ensino privado é livre, com autorização e avaliação do Estado,
   e que só a União faz a lei de diretrizes e bases da educação
        |
2. Leis federais, aprovadas pelo Congresso
   LDB (Lei 9.394/1996), Lei do Sinaes (Lei 10.861/2004), CLT
        |
3. Decretos, assinados pelo Presidente para regulamentar as leis
   Decreto 9.235/2017 (regulação), Decreto 12.456/2025 (educação a distância)
        |
4. Resoluções e pareceres do CNE e da CONAES
   diretrizes curriculares, extensão, NDE
        |
5. Portarias do MEC
   procedimentos, prazos, instrumentos de avaliação
        |
6. Instrumentos e notas técnicas do INEP
   como a visita de avaliação e as notas (CPC, IGC) são feitas na prática

Ao lado: convenções coletivas de trabalho
   acordos entre sindicato de professores e sindicato de mantenedoras,
   reconhecidos pela Constituição (art. 7º, XXVI), valem por estado ou região
```

Abaixo de tudo isso estão os documentos de cada instituição, como estatuto, regimento e projeto pedagógico de curso. Eles seguem as normas, mas ficam fora da base, que não guarda dado de nenhuma instituição.

## Cada degrau na base

| degrau | norma | o que tem na base |
| --- | --- | --- |
| 1 | Constituição Federal | [trecho sobre educação](01-constituicao.md) |
| 2 | LDB, Lei 9.394/1996 | [texto completo com guia de leitura](02-ldb.md) e [histórico desde 1996](02-ldb-historico.md); regra [RA-REG-002](../regras/regulacao/RA-REG-002-universidade-corpo-docente.md) |
| 2 | Lei do Sinaes, Lei 10.861/2004 | ainda sem texto nem regra própria |
| 2 | CLT, artigos sobre o professor | ainda sem texto nem regra própria |
| 3 | Decreto 9.235/2017 | regras [RA-REG-001](../regras/regulacao/RA-REG-001-funcoes-do-estado.md) e [RA-REG-003](../regras/regulacao/RA-REG-003-centro-universitario-corpo-docente.md) |
| 3 | Decreto 12.456/2025 | regras [RA-EAD-001](../regras/ead/RA-EAD-001-formatos-de-oferta.md) a [RA-EAD-004](../regras/ead/RA-EAD-004-cursos-so-presenciais.md) |
| 4 | Resolução CNE/CES 7/2018 | regra [RA-REG-004](../regras/regulacao/RA-REG-004-extensao-10-por-cento.md) |
| 4 | Resolução CONAES 1/2010 | regra [RA-AVA-004](../regras/avaliacao/RA-AVA-004-nde-composicao.md) |
| 5 | Portaria MEC 1.383/2017 | regra [RA-AVA-001](../regras/avaliacao/RA-AVA-001-instrumento-cursos-pesos.md) |
| 6 | Instrumentos e notas técnicas do INEP | regras [RA-AVA-001](../regras/avaliacao/RA-AVA-001-instrumento-cursos-pesos.md), [RA-AVA-002](../regras/avaliacao/RA-AVA-002-indicadores-corpo-docente.md), [RA-AVA-003](../regras/avaliacao/RA-AVA-003-cpc-corpo-docente.md) e [RA-AVA-005](../regras/avaliacao/RA-AVA-005-revisao-do-sinaes.md) |
| ao lado | Convenção coletiva SinproSP, Fepesp e Semesp | regras [RA-TRB-001](../regras/trabalhista/RA-TRB-001-hora-aula-50-minutos.md) a [RA-TRB-007](../regras/trabalhista/RA-TRB-007-garantia-semestral.md), todas da convenção de 2024 e marcadas como históricas |

As regras [RA-DOC-001](../regras/docente/RA-DOC-001-regimes-de-trabalho.md) e [RA-DOC-002](../regras/docente/RA-DOC-002-regime-nao-e-forma-de-pagamento.md), sobre regime de trabalho do docente, ainda se apoiam só em fonte secundária. A norma de origem delas está por conferir.

## Como ler esta pasta

Os arquivos são numerados na ordem da escada. A LDB tem também um arquivo de histórico, com o texto de 1996 e cada mudança feita depois. Cada arquivo de norma traz o texto oficial, um guia do que importa para o ensino superior privado e o link para as regras que saem dela. O texto foi copiado da versão compilada do Planalto, que é de domínio público, sem os trechos revogados. Em caso de dúvida, vale o texto publicado no Diário Oficial.

Cada arquivo de norma começa com um cabeçalho de dados (id, título, tipo, degrau, link oficial, data da conferência e arquivo de histórico) e marca cada artigo com uma âncora, como `<a id="art-47"></a>`. Assim dá para linkar um artigo direto, como [LDB, art. 47](02-ldb.md#art-47), e o site publica uma página por artigo. A verificação automática confere o cabeçalho e as âncoras, mas não o texto da lei. Quando uma norma mudar, o arquivo dela é atualizado no mesmo pull request que ajusta as regras afetadas.
