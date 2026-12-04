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
| Tamanho do box "15R" | **PENDENTE** | O que "R" significa no Profit (tick ou ponto); box em pontos; reversão (1 ou 2 boxes); se o box fecha pela máxima e pela mínima ou só pelo último preço |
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
5. MT5: Ctrl+U → WINZ26 → aba Ticks → pedir um dia de junho de 2026 e um de 2022. Dizer o
   que aparece. Isso mostra se o MT5 da XP tem histórico de ticks.
6. Reenviar `WIN_N_M5.csv` (os controles dependem dele).

Até lá: nenhuma linha de P&L.
