# Conferência de dados e regras — Renko 15R + MACD no WIN (hipótese 60)

Data: 04/12/2026. Protocolo: [TESTE_MULTIESTRATEGIA_WIN.md](TESTE_MULTIESTRATEGIA_WIN.md).
Estado: **conferência feita, nenhuma medição financeira, nenhum código de estratégia novo.**
O teste está **bloqueado** pelos itens marcados como PENDENTE abaixo.

## 1. Datas permitidas

| Janela | Uso |
|---|---|
| 10/11/2021 a 30/06/2026 | Desenvolvimento. **Exploratório:** é o mesmo histórico de 59 hipóteses; força e aceleração foram escolhidas porque deram pista nele |
| 01/07/2026 a 10/11/2026 | **Reserva. Proibido.** `criterios.toml` não muda |
| 11/11/2026 em diante | Dados novos (prospectivos). Únicos que podem confirmar uma pista |

## 2. Dados

| Item | Situação |
|---|---|
| M5 do WIN$N (11/2021–11/2026) | Existia, mas fica fora do Git (`dados/`). **Esta sessão roda num servidor novo, e o arquivo não está aqui: precisa ser reenviado** |
| Negócios (ticks) do WIN por vencimento, 11/2021–06/2026 | **PENDENTE.** Não temos. Fonte a confirmar: histórico de ticks do MT5 da XP (profundidade desconhecida), exportação do Profit ou compra de dados na B3 |
| Volume por negócio, para a VWAP | **PENDENTE**, junto com os ticks. Com M5, só dá para uma VWAP aproximada (preço típico × volume do candle), identificada como `vwap_m5_aprox` |
| Fuso, pregões, pausas | Conferidos para o M5 (`b3/DADOS.md`, `b3/PAUSAS_CONFERIDAS.toml`). Os ticks, quando chegarem, precisam da mesma conferência |
| Rolagem | O M5 contínuo tem salto médio de +1,84% no vencimento. Um Renko construído sobre a série contínua gera **boxes falsos** na rolagem. O correto é um Renko por vencimento, ou uma série ajustada antes de construir os boxes (a escolha fica PENDENTE) |

**Por que o M5 não basta para o Renko.** O candle típico de 5 min do WIN tem 150 pontos. Se
15R for 15 ticks (75 pontos), cabem cerca de 2 boxes num candle comum. Se forem 15 pontos,
cabem 10. Em ambos os casos o M5 não diz se a máxima veio antes da mínima. Então a ordem
dos boxes, o momento do box branco, o fechamento do 2º box e o preço de entrada ficam
**indeterminados**. Um Renko feito com M5 serviria só como aproximação declarada
(`renko_m5_aprox`) e não poderia aprovar nada.

## 3. Regras: o que está congelável e o que falta

| Regra | Situação | O que falta |
|---|---|---|
| Tamanho do box "15R" | **Informado pelo Juares em 04/12/2026; implementado em `motor/renko.py`** | Corpo 70, continuação 75 e reversão 145, contadas do fechamento anterior. Box só pelo último negócio. Ainda PENDENTE: a âncora do primeiro box e se o horário que o Profit mostra é o de abertura ou o de fechamento do box |
| Paridade dos boxes com o Profit | **PENDENTE** | 3 a 5 pregões datados com print do gráfico Renko, para conferir box a box |
| Cor branca (alerta) | **PENDENTE** | A fórmula da coloração `2MV_PADRAO`. É regra do Profit; sem o código ou a definição escrita, não dá para reproduzir |
| Cor das médias (verde/vermelha) | **PENDENTE** | Fórmula de `2MV_PADRAO` (média 21 e histograma) e de `2MV_MEDIA` (média 89) |
| Tipo das médias 21 e 89 | **PENDENTE** | Exponencial ou aritmética; calculadas sobre o fechamento do box? |
| MACD "55, 26, 09" | **PENDENTE** | No MACD padrão a média rápida é menor que a lenta (12, 26, 9). Aqui 55 > 26, então a ordem do painel deve ser lenta, rápida, sinal. Precisa de print da janela de configuração |
| "Média de 9 do histograma" | **PENDENTE** | Se é a linha de sinal do MACD ou uma média de 9 aplicada ao próprio histograma (são coisas diferentes) |
| Contagem dos 2 boxes após o branco | Congelável | Entrada avaliada ao fechar o 2º box completo depois do branco; execução no próximo preço negociado |
| Rearmar o alerta | **PENDENTE** | Um novo branco antes de completar os 2 boxes reinicia a contagem ou é ignorado? |
| "Evitar lateralização" | **PENDENTE, sem definição objetiva** | Precisa de regra mensurável congelada antes, ou sai da v1. Não vou escolher depois de ver dados |
| Stop na média 89 | Congelável | Compra: média 89 do box confirmado arredondada para baixo ao tick, menos 1 tick. Venda: simétrico. Nunca afastar |
| Distância máxima do stop | **PENDENTE** | A média 89 pode ficar longe. Sem um teto (ou regra de "não entra"), o risco por operação varia sem limite |
| Alvo na banda VWAP | **PENDENTE** | Âncora (início do pregão?), desvio (1, 2 ou 3), "pouco antes" = quantos ticks, e o que fazer se o preço já passou da banda |
| Saída no cruzamento da média 9 do MACD | **PENDENTE** | "Permite sair" é decisão discricionária. Num teste precisa ser sempre ou nunca: viram duas variantes registradas antes |
| Média 25 do MACD (saída obrigatória) | Congelável como variante | A definir se é média do histograma ou do MACD |
| Média 50, região 000, média de preço 200 | **Fora da v1** | São referência visual ou "orientam". Sem tolerância numérica, não entram. Ficam registradas como não testadas |
| Parcial com 2 contratos | **PENDENTE** | Distância da parcial; e "condução do saldo" precisa de regra (stop no preço de entrada? segue a média 21?) |

## 4. Controles (já existem no motor)

| Controle | Hipótese de origem | Versão proposta para o comparativo | Saídas | Resultado anterior no WIN |
|---|---|---|---|---|
| Candle de força, 5 min | 21 (rodada 6) | Parâmetros congelados do robô: N 20, k 3, corpo ≥ 60%, stop 0,5% | Sinal contrário, stop, zeragem 18h00 | 21b: fator 0,84, −R$ 6.255 · 58: fator 0,89 |
| Aceleração do canal, 15 min | 47 (rodada 9) | Parâmetros congelados do robô: N 40, R² 0,5, stop 2% | Alvo (linha de retorno + largura), volta à média, sinal contrário, stop, zeragem | 47: fator 1,17, +R$ 856, 101 ops · 59: fator 0,91 |

Os parâmetros fixos do robô evitam escolher pelo resultado. Mas foram congelados com base
no WDO, e as duas regras **já foram reprovadas no WIN**.

Regra comum: 1 contrato, custo de robô XP + 1 tick por lado, entradas até 17h30, zeragem
18h00, nada para o dia seguinte, medição com R$ 100 mil.

## 5. Combinação: pontos que o protocolo deixa abertos

1. **Relógio comum.** A força decide em 5 min, a aceleração em 15 min e o Renko a cada box.
   Proposta: "simultâneo" = sinais que apontam para a mesma abertura de execução no M5.
2. **Gestão.** Quem abriu a posição a gerencia com as próprias saídas. Um sinal de outra
   regra no mesmo sentido é registrado como bloqueado. No sentido contrário, também é
   bloqueado (não inverte). A confirmar.
3. **Base perdedora.** Força + aceleração no WIN parte de duas regras reprovadas. Se o Renko
   "melhorar o conjunto", pode ser só por ocupar o lugar de operações ruins. Por isso o
   protocolo pede, e eu mantenho: medir o Renko **isolado** primeiro e separar operações
   substituídas de operações exclusivas.

## 6. O que destrava o teste

Itens para o Juares obter no Profit e no MT5:
1. Print da configuração do gráfico Renko 15R (tamanho, reversão, tipo).
2. Código ou definição de `2MV_PADRAO` e `2MV_MEDIA`. No Profit: botão direito na coloração
   → editar, ou Editor de Estratégias. Se estiver bloqueado, print das configurações.
3. Prints das configurações do MACD, das médias 21/89 e da VWAP com bandas.
4. De 3 a 5 exemplos datados (data e hora) de box branco seguido de entrada, de preferência
   anteriores a 07/2026 ou posteriores a 11/11/2026.
5. MT5: Ctrl+U → aba Ticks → **WINM26 em 10/06/2026** e **WINM22 em 10/06/2022** (exemplos
   corrigidos pelo Juares). Dizer o que aparece. Isso mostra se o MT5 da XP guarda histórico
   de ticks e de contratos vencidos.
6. Reenviar `WIN_N_M5.csv` (os controles dependem dele).

Até lá: nenhuma linha de P&L.

## 7. Construtor do Renko (04/12/2026)

`motor/renko.py`, conferido em `tests/test_renko.py` só com preços artificiais (âncora 100.000):

| Caso | Preços | Box esperado e obtido |
|---|---|---|
| Corpo 70 | 100.000 → 100.074 → 100.075 | 74 não forma box; 75 forma alta de 100.005 a 100.075 |
| Continuação 75 | fechamento 100.075 → 100.149 → 100.150 | 149 não forma; 150 forma alta de 100.080 a 100.150 |
| Reversão 145 | fechamento 100.150 → 100.006 → 100.005 | 006 não forma; 005 forma baixa de 100.075 a 100.005 (1 tick abaixo da abertura anterior) |

Também testados: a simetria entre alta e baixa; um salto num único negócio, que gera vários
boxes com o mesmo horário; a ausência de dado futuro (um prefixo dos negócios gera um prefixo
dos boxes); a entrada no negócio seguinte ao que fecha o 2º box depois do alerta; a leitura
dos ticks do MT5, que descarta as linhas só de cotação; e a recusa de arquivo com dias da
reserva.

**Comando para a primeira conferência real** (um pregão, fora da reserva):

```
python -m motor renko-b3 --ticks dados/B3/ticks/WINM26_20260610.csv --alerta HH:MM:SS
```

Mostra o box de alerta (o último completado até o horário informado), o horário do 2º box
completo depois dele e o primeiro negócio em que seria possível entrar. Compare com o print
do Profit. Se não bater, as causas prováveis, em ordem: a âncora; o horário do Profit ser o
de abertura do box; a diferença no histórico carregado.

**Sinais que ficam impossíveis sem as fórmulas:**
- Sem `2MV_PADRAO`: **o box branco**, que é o gatilho de toda entrada. Sem ele, **nenhuma
  operação pode ser gerada**. Também ficam impossíveis a cor verde/vermelha da média 21 e a
  cor do histograma.
- Sem `2MV_MEDIA`: a cor verde/vermelha da média 89.
- Reproduzíveis sem as fórmulas, mas ainda pendentes de confirmação: preço acima/abaixo das
  médias 21 e 89 (falta o tipo de média), histograma acima de zero e da sua média de 9 (falta
  a ordem 55/26/9 e a definição da média de 9) e o stop na média 89 (falta o tipo de média).

Resultado financeiro: **pendente**. Só depois de confirmar a correspondência com o Profit e
de congelar as saídas.

## 8. Reenvio do M5 (04/12/2026)

O Juares reenviou os dois arquivos pelo chat. Ficam em `dados/B3/`, fora do Git. `conferir-b3`
passou nos dois, com as pausas conferidas e a reserva excluída:

| | Linhas | Candles de desenvolvimento (até 06/2026) | SHA-256 |
|---|---:|---:|---|
| WIN$N M5 | 138.756 | 128.402 | `651f10d4…3cb44f6` |
| WDO$N M5 | 140.008 | 129.566 | `5b8167f4…1222a26` |

O número de linhas é igual ao da exportação de 10/11/2026 (`b3/DADOS.md`): 10/11/2021 a
10/11/2026.

Os controles (força e aceleração) **não foram rodados de novo**. O protocolo exige os
**mesmos pregões** do Renko, e esse período depende de até onde existe histórico de ticks.
Rodar agora os 4,5 anos daria uma comparação com outra amostra.

## 9. Execução pedida em 05/12/2026 (stop 100 e filtro de tendência)

| Etapa | Situação |
|---|---|
| 1. Testes técnicos com preços artificiais | **Feita.** `tests/test_renko.py` (20) + `tests/test_hipotese60.py` (21): construtor, tendência por pivôs causais, médias, stop negócio a negócio (toque, salto, sem esperar o box, zeragem), custos nas duas pontas, conflitos do conjunto e métricas. Suíte: 241 passaram e 4 foram pulados |
| 2. Pregão real × Profit | **Não feita.** Não há arquivo de ticks nem print datado do Profit |
| 3. Medição financeira | **Bloqueada** (abaixo) |

O que impede a medição financeira, item por item:
1. **Ticks do WIN:** nenhum arquivo. Sem eles não há boxes reais nem stop negócio a negócio.
2. **Box branco:** a fórmula `2MV_PADRAO` não chegou. Sem alerta, o Renko não gera nenhuma
   entrada, com ou sem o filtro de médias.
3. **Cores das médias e do histograma** (`2MV_PADRAO`, `2MV_MEDIA`): exigidas pelo setup
   além do filtro estrutural. O protocolo proíbe inferir a cor pela inclinação.
4. **MACD:** a ordem 55/26/9 e a "média de 9 do histograma" não foram confirmadas.
5. **Saída além do stop:** o alvo na banda VWAP não tem âncora, desvio nem distância
   definidos. A saída pelo MACD é opcional ("permite"). Sem isso, a única saída seria o stop
   ou a zeragem, o que seria outra estratégia.
6. **Dois contratos:** a distância da parcial e a condução do saldo não estão definidas.

Alerta de risco, medido só no M5 de desenvolvimento (11/2021–06/2026): a amplitude mediana
do candle de 5 min do WIN é de 150 pontos, e 78% dos candles passam de 100 pontos (92% em
2026, com mediana de 230). Um stop de 100 pontos fica dentro do ruído de um único candle de
5 min. A rodada 11 mostrou o que acontece nesse caso: stops dentro do ruído levaram a força
a perder até antes dos custos. O stop e o box são fixos em pontos, enquanto o WIN foi de
~111 mil (2022) para ~183 mil (2026). O mesmo stop vale 0,09% do preço em 2022 e 0,055% em
2026.

## 10. Execução pedida em 05/12/2026 (saídas pelo MACD, 1 e 2 contratos)

**Medido no histórico real (M5, 11/2021–06/2026):** só os controles (força, aceleração e
os dois juntos). Os resultados estão no adendo de 05/12 do `HIPOTESES.md`.

**Conferido só com preços artificiais** (`tests/test_hipotese60.py`, 31 testes):
- histograma e média 9 sem dado futuro;
- confirmação de entrada pelo MACD na compra e na venda;
- 1 contrato: só sai ao perder o 25, e tocar 25 não é passagem;
- 2 contratos: parcial na média 9, uma única vez, e saldo no 25. Se os dois sinais caem
  no mesmo box, zera só o que está aberto;
- venda espelhada;
- stop protegendo o saldo depois da parcial e stop antes de qualquer box;
- zeragem às 18h00.

Suíte: 251 passaram e 4 foram pulados.

**Ticks por vencimento disponíveis:** nenhum. Esta sessão não tem acesso ao MT5. A sondagem
do WINM26 (10/06/2026) e do WINM22 (10/06/2022) depende do Juares.

**O que falta para medir o Renko, em ordem:**
1. `2MV_PADRAO`: sem o box branco não há nenhuma entrada.
2. Ticks do WIN por vencimento, de 11/2021 a 06/2026, ou pelo menos de um pregão para a
   conferência.
3. Exemplo datado do Profit para conferir o box branco, o 2º box e o preço de entrada.
4. Cores das médias (`2MV_PADRAO`, `2MV_MEDIA`).
5. No Profit: a ordem do MACD 55/26/9, o tipo da média 9 do histograma e a escala do
   histograma. O nível 25 só tem sentido na mesma escala.
6. O instante de confirmação dos cruzamentos e a regra de rearmar o alerta.
