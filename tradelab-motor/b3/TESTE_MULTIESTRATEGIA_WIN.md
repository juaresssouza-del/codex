# Teste histórico multiestratégia do WIN

## Objetivo
Medir a contribuição incremental do Renko 15R com MACD para o conjunto de sinais do TradeLab. Claude deve começar pela conferência de dados e regras. Estado inicial: especificação parcial, sem medição financeira.

## Estratégias e comparação
Usar as implementações existentes de força e aceleração do canal. Identificar hipótese, versão, parâmetros e saídas de cada controle antes do teste. Rodar nos mesmos pregões do WIN com os mesmos custos, horários, capital e limite de exposição. Medir cada regra isolada, depois força + aceleração e finalmente o mesmo conjunto com Renko. Para este comparativo propõe-se uma posição de um contrato por vez, primeiro sinal elegível, sem aumentar posição; sinais simultâneos opostos ficam de fora, sinais coincidentes na mesma direção contam uma única entrada, com prioridade fixa força, aceleração, Renko para atribuição e gestão. Registrar também os sinais bloqueados. Separar o cenário de parcial com dois contratos e compará-lo apenas sob risco equivalente. Não escolher estratégia pelo resultado recente.

## Sinais Renko do Prof. Masuda
WIN, Renko 15R no padrão Profit, alerta no box branco. Contar dois boxes completos posteriores ao alerta. Avaliar a entrada ao fechar o segundo e simular execução no próximo preço negociável. Em alta, exigir preço acima das médias de 21 e 89, ambas verdes, histograma MACD acima de zero e da média de 9 do próprio histograma. Venda com todas as condições invertidas e médias vermelhas. Filtro obrigatório antes de abrir posição: só comprar em tendência de alta e só vender em tendência de baixa. Em mercado lateral ou com tendência indeterminada, ficar de fora. Antes da medição financeira, definir como classificar o regime usando apenas informações disponíveis no instante do sinal. Painel do Profit mostra MACD 55, 26, 09 nessa ordem. Regras de cor 2MV_PADRAO no gráfico, média 21 e histograma; 2MV_MEDIA na média 89.

Stop loss fixo de 100 pontos desde o preço efetivo de entrada no WIN. Na compra, disparar ao atingir ou atravessar entrada − 100; na venda, entrada + 100. Monitorar negócio a negócio desde a entrada e proteger toda a quantidade ainda aberta, inclusive após parcial, sem aguardar fechamento de box. Contabilizar o preço efetivo de saída e os custos. Alvo pouco antes da banda VWAP de resistência na compra ou suporte na venda. Com dois contratos, parcial de um e condução do saldo. Cruzar a média 9 do MACD contra a posição permite sair; na variante com média 25, cruzá-la contra a posição exige saída. Média 50 é referência visual. Região de final 000 e média de preço 200 também orientam encerramento.

## Antes de medir rentabilidade
1. Registrar previamente em HIPOTESES.md a hipótese e as escolhas de modelagem. Manter criterios.toml e a reserva desde julho de 2026. O pedido autoriza preparar o teste histórico; identificar datas permitidas e declarar a reutilização do histórico como exploratória.
2. Obter histórico de negócios do WIN por vencimento, com sequência, preços e volume para VWAP. Validar fuso, pregões, pausas e rolagem. Se houver apenas M5, registrar a limitação: o percurso intrabar e o preço de execução do Renko ficam indeterminados.
3. Conferir com Profit o tamanho e a reversão do 15R, paridade de boxes, fórmula das cores (incluindo branco), classificação da tendência, tipos de médias e ordem dos parâmetros MACD. Validar sobre exemplos datados antes de usar o P&L. Congelar a banda VWAP, âncora, desvio, distância da parcial, tolerâncias do 000 e da média 200, regra de rearmar alerta e tratamento da saída opcional na média 9. Se faltarem dados, identificar o campo pendente. Qualquer aproximação deve ter identificação própria.
4. Validar primeiro com dados artificiais: contagem após o branco, simetria, ausência de dados futuros, conflitos de sinais, saídas parciais e custos nas duas pontas. Executar com preços negociáveis e registrar slippage uma única vez. Nenhuma ordem real.

## Entrega do Claude
Publicar período, fonte, versão das regras, quantidade de pregões e de operações, ganhos, perdas, empates, acerto, líquido, expectativa, fator de lucro, pior queda e critérios de aprovação. Comparar a diferença diária entre conjunto com e sem Renko, exposição, sinais exclusivos e operações substituídas. Apontar se a melhora veio das entradas ou de assumir mais risco. Validar qualquer pista em simulação prospectiva.

[Vídeo de referência](https://youtu.be/_mN5jTQ4AfE) · [Página TradeLab](https://chatgpt.com/space/page_ab5c5770dd2c8191b3fc7053ca9a43d7)

## Leitura da tendência por topos e fundos
Em alta, os topos e os fundos relevantes ficam sucessivamente mais altos: procurar apenas compra. Em baixa, ambos ficam sucessivamente mais baixos: procurar apenas venda. Se os topos voltam à mesma região de resistência e os fundos à mesma região de suporte, o preço oscila em faixa: bloquear entradas. Estrutura mista ou insuficiente também bloqueia entradas. Um movimento contrário pode ser uma correção enquanto a estrutura predominante estiver preservada. Conferir o contexto do gráfico maior antes de interpretar o movimento no menor. O filtro autoriza procurar o sinal Renko + MACD; a entrada continua dependendo do box branco e das demais confirmações.

Antes do backtest, registrar como confirmar um topo ou fundo relevante, quantos comparar, a tolerância para níveis semelhantes e os períodos de contexto e execução. Usar apenas pivôs já confirmados no instante do sinal, sem retroagir a confirmação ao candle do extremo. Os três topos e fundos desenhados são exemplos visuais.
