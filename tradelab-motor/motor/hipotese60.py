"""Hipótese 60 (Renko 15R + MACD no WIN): peças que já têm regra definida no protocolo.

- Médias exponenciais sobre fechamentos de boxes completos.
- Topos e fundos com o "Detector de Topos e Fundos" de período 2, confirmados só quando os
  2 boxes posteriores existem (nunca retroage ao box do extremo).
- Tendência estrutural: compara os dois últimos topos e os dois últimos fundos confirmados,
  desigualdade estrita. Alta só se os dois subirem; baixa só se os dois caírem; o resto
  (faixa, estrutura mista, histórico insuficiente) bloqueia.
- Variante com médias: fechamento acima da 21, 21 acima da 89 e as duas acima do próprio
  valor no box anterior (venda invertida). Empate ou falta de histórico bloqueia.
- Saída: stop fixo de 100 pontos desde o preço efetivo da entrada, conferido negócio a
  negócio, sem esperar box; zeragem às 18h00.
- Custos: R$ 1,35 por contrato e lado (robô XP) e 1 tick de slippage por lado, aplicado
  uma única vez, no resultado, sobre preços efetivamente negociados.
- Conjunto: uma posição por vez entre várias estratégias, a partir das operações de cada
  uma simulada sozinha.

NÃO está aqui, por falta de regra: o box branco e as cores (fórmulas `2MV_PADRAO` e
`2MV_MEDIA` do Profit), o MACD 55/26/9 (ordem e "média de 9 do histograma" não
confirmadas), o alvo na banda VWAP, a parcial com 2 contratos e as saídas pelo MACD.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .futuros import CONTRATOS, CUSTOS

WIN = CONTRATOS["WIN"]
STOP_PONTOS = 100.0
ZERAGEM_MIN = 18 * 60


def ema(x, n: int) -> np.ndarray:
    """Média exponencial com alfa 2/(n+1), semeada pela média simples dos n primeiros.
    PENDENTE: a semente usada pelo Profit."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    a = 2.0 / (n + 1)
    out[n - 1] = x[:n].mean()
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def pivos(boxes: pd.DataFrame, periodo: int = 2) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Topos e fundos de período `periodo`: máxima (mínima) do box estritamente maior (menor)
    que a dos `periodo` boxes anteriores e dos `periodo` posteriores. Confirmado no box
    i + periodo. Máxima/mínima do box = maior/menor entre abertura e fechamento."""
    alto = np.maximum(boxes["abertura"].to_numpy(), boxes["fechamento"].to_numpy())
    baixo = np.minimum(boxes["abertura"].to_numpy(), boxes["fechamento"].to_numpy())
    topos, fundos = [], []
    for i in range(periodo, len(boxes) - periodo):
        viz = np.r_[i - periodo:i, i + 1:i + periodo + 1]
        if (alto[i] > alto[viz]).all():
            topos.append((i, i + periodo, alto[i]))
        if (baixo[i] < baixo[viz]).all():
            fundos.append((i, i + periodo, baixo[i]))
    cols = ["box", "confirmado_em", "preco"]
    return pd.DataFrame(topos, columns=cols), pd.DataFrame(fundos, columns=cols)


def tendencia_estrutural(boxes: pd.DataFrame, periodo: int = 2) -> np.ndarray:
    """Por box k: 1 (alta), -1 (baixa) ou 0, usando só pivôs confirmados até k."""
    topos, fundos = pivos(boxes, periodo)
    out = np.zeros(len(boxes), dtype=np.int8)
    for k in range(len(boxes)):
        t = topos.loc[topos["confirmado_em"] <= k, "preco"].to_numpy()[-2:]
        f = fundos.loc[fundos["confirmado_em"] <= k, "preco"].to_numpy()[-2:]
        if len(t) < 2 or len(f) < 2:
            continue
        if t[1] > t[0] and f[1] > f[0]:
            out[k] = 1
        elif t[1] < t[0] and f[1] < f[0]:
            out[k] = -1
    return out


def alinhamento_medias(fech, e21, e89) -> np.ndarray:
    """1 = compra permitida, -1 = venda permitida, 0 = bloqueia (inclui empate e NaN)."""
    fech, e21, e89 = (np.asarray(v, dtype=float) for v in (fech, e21, e89))
    p21 = np.r_[np.nan, e21[:-1]]
    p89 = np.r_[np.nan, e89[:-1]]
    with np.errstate(invalid="ignore"):
        compra = (fech > e21) & (e21 > e89) & (e21 > p21) & (e89 > p89)
        venda = (fech < e21) & (e21 < e89) & (e21 < p21) & (e89 < p89)
    return np.where(compra, 1, np.where(venda, -1, 0)).astype(np.int8)


def simular_saida(tempos, precos, i_entrada: int, lado: int, stop: float = STOP_PONTOS,
                  zeragem_min: int = ZERAGEM_MIN) -> dict:
    """Percorre os negócios depois da entrada. Stop ao atingir ou atravessar entrada ∓ stop,
    no preço do negócio que o acionou; zeragem no primeiro negócio a partir das 18h00."""
    tempos = pd.DatetimeIndex(tempos)
    precos = np.asarray(precos, dtype=float)
    entrada = precos[i_entrada]
    nivel = entrada - lado * stop
    minutos = tempos.hour * 60 + tempos.minute
    for k in range(i_entrada + 1, len(precos)):
        if (lado == 1 and precos[k] <= nivel) or (lado == -1 and precos[k] >= nivel):
            return {"i_saida": k, "preco_saida": precos[k], "motivo": "stop"}
        if minutos[k] >= zeragem_min:
            return {"i_saida": k, "preco_saida": precos[k], "motivo": "zeragem 18h00"}
    k = len(precos) - 1
    return {"i_saida": k, "preco_saida": precos[k], "motivo": "fim dos dados"}


def resultado(entrada: float, saida: float, lado: int, contratos: int = 1) -> dict:
    """Resultado em R$ com custo de robô XP e 1 tick de slippage por lado (uma vez)."""
    c = CUSTOS["WIN"]
    brutos = lado * (saida - entrada)
    liquidos_pts = brutos - 2 * c.slippage_ticks * WIN.tick
    liquido = contratos * (liquidos_pts * WIN.valor_ponto - 2 * c.custo_lado)
    return {"pontos_brutos": brutos, "liquido": liquido}


def conjunto(ops: pd.DataFrame, prioridade: tuple[str, ...], janela: str = "5min"
             ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Uma posição por vez. `ops` = operações de cada estratégia simulada sozinha (colunas
    estrategia, entrada, saida, lado, ...). Entradas na mesma janela de execução (abertura
    do M5) são simultâneas: lados opostos ficam todas de fora; mesmo lado conta uma só, pela
    prioridade. Entrada com posição aberta é bloqueada; entrar no instante da saída pode."""
    if ops.empty:
        return ops.copy(), ops.assign(motivo=pd.Series(dtype=str))
    rank = {e: i for i, e in enumerate(prioridade)}
    o = ops.assign(_janela=ops["entrada"].dt.floor(janela), _rank=ops["estrategia"].map(rank))
    o = o.sort_values(["_janela", "_rank", "entrada"], kind="stable")
    aceitas, bloqueadas = [], []
    livre_em = pd.Timestamp.min
    for _, grupo in o.groupby("_janela", sort=True):
        if grupo["lado"].nunique() > 1:
            for _, r in grupo.iterrows():
                bloqueadas.append({**r.to_dict(), "motivo": "oposto simultâneo"})
            continue
        escolhida = None
        for _, r in grupo.iterrows():
            if escolhida is not None:
                bloqueadas.append({**r.to_dict(), "motivo": "coincidente"})
            elif r["entrada"] < livre_em:
                bloqueadas.append({**r.to_dict(), "motivo": "posição ocupada"})
            else:
                escolhida = r
                aceitas.append(r.to_dict())
                livre_em = r["saida"]
    tira = ["_janela", "_rank"]
    a = pd.DataFrame(aceitas).drop(columns=tira).reset_index(drop=True)
    b = (pd.DataFrame(bloqueadas).drop(columns=tira) if bloqueadas
         else ops.iloc[0:0].assign(motivo=pd.Series(dtype=str)))
    return a, b.reset_index(drop=True)


def metricas(ops: pd.DataFrame) -> dict:
    """Empate = 0 ponto bruto (o custo ainda é pago). Pior queda sobre o acumulado das
    operações fechadas, a partir de zero."""
    liq = ops["liquido"].to_numpy(float)
    emp = ops["pontos_brutos"].to_numpy(float) == 0
    ganhos = int(((liq > 0) & ~emp).sum())
    perdas = int(((liq <= 0) & ~emp).sum())
    bruto_g = liq[liq > 0].sum()
    bruto_p = -liq[liq < 0].sum()
    acum = np.r_[0.0, np.cumsum(liq)]
    queda = float((np.maximum.accumulate(acum) - acum).max())
    n = len(liq)
    return {
        "operacoes": n, "ganhos": ganhos, "perdas": perdas, "empates": int(emp.sum()),
        "acerto_pct": 100.0 * ganhos / n if n else 0.0,
        "liquido": float(liq.sum()), "expectativa": float(liq.mean()) if n else 0.0,
        "fator_lucro": float(bruto_g / bruto_p) if bruto_p > 0 else float("inf"),
        "pior_queda": queda,
    }
