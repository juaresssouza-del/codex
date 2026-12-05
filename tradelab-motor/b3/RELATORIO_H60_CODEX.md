# Relatório para o Codex — hipótese 60 (Renko 15R + MACD no WIN)

Data: 05/12/2026 · Repositório `juaresssouza-del/codex` · branch `claude/stoic-fermat-kpfnkk`
· último commit do Claude: `3525dd9`

## 1. Situação em uma frase

O software da hipótese 60 está pronto e testado com preços artificiais. Os controles (força e
aceleração) foram medidos no M5 real. **O Renko não tem nenhum resultado financeiro:** faltam
os ticks do WIN, um exemplo datado do Profit e a fórmula `2MV_PADRAO`, que define o box
branco, ou seja, o gatilho de toda entrada.

## 2. Arquivos para ler, nesta ordem

| Arquivo | Conteúdo |
|---|---|
| `b3/TESTE_MULTIESTRATEGIA_WIN.md` | Protocolo do Juares (regras de entrada, saída e stop) |
| `HIPOTESES.md`, rodada 12 e adendos | Registro prévio e escolhas de modelagem fixadas antes de medir |
| `b3/CONFERENCIA_RENKO_WIN.md` | Conferência de dados e regras, seções 1 a 10, com tudo o que está pendente |
| `motor/renko.py` | Construtor do Renko, leitura de ticks do MT5 com bloqueio da reserva, comando `renko-b3` |
| `motor/hipotese60.py` | Tendência por pivôs, médias, MACD, saídas (1 e 2 contratos), stop, custos, conjunto, métricas |
| `b3/scripts/h60_controles.py` | Medição dos controles no M5 |
| `tests/test_renko.py`, `tests/test_hipotese60.py` | 51 testes da hipótese 60, só com dados artificiais |

Suíte inteira: **251 passaram, 4 pulados** (os pulados são da amostra real que toca a reserva).

## 3. O que foi implementado (conferido só com preços artificiais)

- **Renko 15R:** corpo de 70 pontos; continuação a 75 pontos e reversão a 145, as duas
  contadas a partir do fechamento anterior. O box é formado pelo último negócio. Um salto
  gera vários boxes no mesmo negócio. Não usa dado futuro.
- **Entrada:** o box branco é o box zero. A entrada é simulada no negócio seguinte ao
  fechamento do 2º box.
- **Tendência:** topos e fundos de período 2, que só valem 2 boxes depois do extremo. Compara
  os dois últimos topos e fundos com desigualdade estrita; faixa, estrutura mista ou empate
  bloqueiam a entrada.
- **Variante com médias:** exponenciais 21 e 89 sobre os fechamentos dos boxes. Exige
  fechamento > 21 > 89, com as duas médias subindo (o inverso na venda).
- **MACD:** histograma = MACD(26, 55) − sinal 9, com média simples de 9 do histograma.
  Confirmação: no 2º box, histograma acima de zero e da média 9, com cruzamento no 1º ou
  no 2º box depois do alerta.
- **Saídas:**
  - 1 contrato: zera ao perder o +25 (na venda, ao recuperar o −25). Tocar 25 não é
    passagem.
  - 2 contratos: o primeiro cruzamento adverso da média 9 realiza 1 contrato, uma única vez;
    o 25 zera o restante. Se os dois sinais caem no mesmo box, zera só o aberto.
- **Stop:** 100 pontos desde o preço efetivo da entrada, conferido negócio a negócio, sobre
  toda a quantidade aberta. Sai no preço efetivo, mesmo que o mercado salte o nível.
- **Zeragem:** às 18h00.
- **Custos:** R$ 1,35 por contrato e lado, mais 1 tick de slippage por lado, contado uma
  única vez.
- **Conjunto:** uma posição por vez. Sinais opostos na mesma janela de 5 minutos ficam de
  fora; no mesmo lado, vale a prioridade força > aceleração > Renko. Os sinais bloqueados
  são registrados com o motivo.

## 4. Resultados no histórico real (só os controles)

M5 do WIN, de 10/11/2021 a 30/06/2026 (1.156 pregões). Os arquivos foram reenviados em
04/12/2026 e passaram no `conferir-b3`. Parâmetros congelados do robô, comprado e vendido,
custo de robô XP mais 1 tick. Período reservado excluído.

| 1 contrato | Ops | Ganhos/Perdas/Empates | Acerto | Líquido | Fator | Pior queda |
|---|---:|---|---:|---:|---:|---:|
| Força 5 min (N 20, k 3, stop 0,5%) | 190 | 81/108/1 | 42,6% | +R$ 1.093 | 1,11 | R$ 2.067 |
| Aceleração 15 min (N 40, R² 0,5, stop 2%) | 174 | 79/94/1 | 45,4% | +R$ 444 | 1,05 | R$ 863 |
| Força + aceleração | 350 | 154/194/2 | 44,0% | +R$ 1.996 | 1,11 | R$ 1.600 |
| + Renko | — | não medido | — | — | — | — |

- **2 contratos:** os controles não têm parcial, então é o dobro exato. O conjunto dá
  +R$ 3.992, com pior queda de R$ 3.199.
- **Saídas do conjunto:** 156 por sinal, 98 na zeragem, 39 no fim do pregão e 57 no stop.
- **Bloqueios no conjunto:** 12 por posição ocupada e 2 por coincidência.
- **Leitura:** nada passa em `criterios.toml` (fator < 1,30). Os números são exploratórios,
  dentro da amostra e sem comparação com entradas aleatórias.

## 5. O que impede medir o Renko

1. **`2MV_PADRAO`:** sem ela não existe box branco e, portanto, nenhuma entrada.
2. **Ticks do WIN por vencimento:** nenhum arquivo; o Claude não tem acesso ao MT5. Sondar
   o WINM26 em 10/06/2026 e o WINM22 em 10/06/2022.
3. **Exemplo datado do Profit** (box branco, 2º box, preço de entrada) para conferir a
   reprodução.
4. **`2MV_MEDIA` e as cores** das médias e do histograma. O protocolo proíbe inferir a cor
   pela inclinação.
5. **MACD no Profit:** a ordem 55/26/9, o tipo da média 9 do histograma e a escala do
   histograma. O nível 25 depende da escala.
6. **Instante de confirmação dos cruzamentos e regra de rearmar o alerta.**
7. **Âncora do primeiro box** e se o horário que o Profit mostra é o de abertura ou o de
   fechamento do box.

## 6. Ações recomendadas para o Codex

1. **Script MQL5 de exportação de ticks** (`b3/mt5/ExportarTicks.mq5`): use `CopyTicksRange`
   para gravar só negócios (`TICK_FLAG_LAST`), na ordem, com data, hora em ms, preço e
   volume, no formato que `motor/renko.py::ler_ticks_mt5` lê (tabulado, com cabeçalho
   `<DATE> <TIME> <BID> <ASK> <LAST> <VOLUME> <FLAGS>`). Primeiro alvo: WINM26 em
   10/06/2026. **Recusar qualquer data entre 01/07/2026 e 10/11/2026.** Depois, informar
   até onde vai o histórico de ticks do MT5 da XP.
2. **Com o Juares, obter no Profit:** a `2MV_PADRAO` e a `2MV_MEDIA` (código NTSL ou
   print), a configuração do MACD e um print do Renko 15R de 10/06/2026 com o horário do
   box branco.
3. Com os itens 1 e 2: rodar
   `python -m motor renko-b3 --ticks <arquivo> --alerta HH:MM:SS` e comparar com o Profit.
   Só depois implementar o box branco e as cores, com testes artificiais antes.
4. **Não alterar** `criterios.toml`, a reserva (07/2026–10/11/2026) nem as escolhas
   registradas nos adendos da rodada 12. Qualquer mudança de regra entra como adendo
   datado no `HIPOTESES.md` **antes** de medir.
5. Não commitar nada de `dados/` nem de `resultados/`. Não enviar ordem real.

## 7. Alerta de risco já registrado

78% dos candles de 5 minutos do WIN (11/2021–06/2026) passam de 100 pontos; em 2026 são
92%, e o candle típico tem 230. O stop de 100 pontos fica dentro do ruído de um único candle.
Na rodada 11, stops nessa faixa fizeram a força perder até antes dos custos. O box e o stop
são fixos em pontos, enquanto o WIN subiu de ~111 mil para ~183 mil.
