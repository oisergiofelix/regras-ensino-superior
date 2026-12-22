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

## A árvore

A escada mostra os degraus. A [árvore de normas](ARVORE.md) mostra as normas uma a uma, cada uma embaixo da norma de onde vem, separadas por ramo: educação, trabalho do professor, acesso e financiamento do aluno, relação com o aluno como consumidor e leis gerais que também valem para a instituição. Ela serve de roteiro: diz o que já tem texto no projeto, o que está planejado e o que falta conferir na fonte oficial.

As normas extraídas têm texto no projeto, completo ou em trecho; muitas outras ainda estão planejadas. A [LDB](leis/LEI-9394-1996.md), com [histórico desde 1996](leis/LEI-9394-1996-historico.md), é o modelo das demais. Norma nova entra como planejada: um arquivo curto, com o cabeçalho, o que a norma faz e o que extrair dela. Das convenções coletivas, que são texto de terceiros, ficam as cláusulas por tema, sem reprodução.

Cada regra aponta, na seção "Base legal", para os artigos e fichas desta pasta que a sustentam. A regra [RA-DOC-001](../regras/docente/RA-DOC-001-regimes-de-trabalho.md), sobre regime de trabalho do docente, combina o art. 93 do Decreto 9.235/2017 com o manual do Censo, que traz os critérios de tempo parcial e de horista.

## Como ler esta pasta

Cada norma tem um arquivo com o id dela no nome, numa pasta pelo tipo:

| pasta | o que guarda |
| --- | --- |
| `constituicao/` | a Constituição |
| `leis/` | leis, leis complementares e decretos-lei |
| `decretos/` | decretos |
| `resolucoes/` | resoluções e pareceres do CNE e da CONAES |
| `portarias/` | portarias do MEC |
| `instrumentos/` | instrumentos e notas técnicas do INEP |
| `convencoes/UF/` | convenções coletivas, uma pasta por estado |

Uma convenção de município fica na pasta do estado, com os municípios no cabeçalho.

O arquivo começa com um cabeçalho de dados. Ali estão o tipo, quem emitiu, o ramo, as datas, o território, de qual norma e artigo ela vem (`fundamento`), se está em vigor, por qual foi substituída, o estado da extração (planejada, trecho ou completa), o link oficial e a data da conferência. Quando o texto está no projeto, ele foi copiado da versão compilada do Planalto, que é de domínio público, sem os trechos revogados. Em caso de dúvida, vale o texto publicado no Diário Oficial.

Cada artigo extraído é marcado com uma âncora, como `<a id="art-47"></a>`. Assim dá para linkar um artigo direto, como [LDB, art. 47](leis/LEI-9394-1996.md#art-47), e o site publica uma página por artigo. A verificação automática confere o cabeçalho, as âncoras, se cada `fundamento` aponta para uma norma que existe e, quando a norma de cima tem texto completo, se o artigo citado existe nela. Ela também confere se a árvore está atualizada. A verificação não confere o texto da lei. Quando uma norma mudar, o arquivo dela é atualizado no mesmo pull request que ajusta as regras afetadas.
