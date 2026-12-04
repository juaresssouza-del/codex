"""Renko construído negócio a negócio, no padrão informado do Profit (hipótese 60).

Mecânica do WIN 15R, informada pelo Juares a partir do Profit (04/12/2026):
- corpo do box: 70 pontos;
- continuação: novo box quando o preço anda 75 pontos além do fechamento anterior, no
  mesmo sentido (o box novo abre 1 tick depois do fechamento anterior);
- reversão: box no sentido contrário quando o preço anda 145 pontos contra, contados a
  partir do fechamento anterior (equivale a 75 além da abertura do último box).

Um box só existe depois de completo; o instante dele é o do negócio que o completou. Um
único negócio que salta vários níveis gera vários boxes com o mesmo instante.

PENDENTE (não confirmado com o Profit): a âncora do primeiro box. Aqui é o primeiro negócio
recebido ou o valor de `ancora`. Como todo o Renko depende de onde começou, a comparação com
o Profit só vale se os dois começarem no mesmo ponto.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ParametrosRenko:
    corpo: float = 70.0
    continuacao: float = 75.0
    reversao: float = 145.0
    tick: float = 5.0

    def __post_init__(self):
        for nome in ("corpo", "continuacao", "reversao"):
            v = getattr(self, nome)
            if v <= 0 or abs(v / self.tick - round(v / self.tick)) > 1e-9:
                raise ValueError(f"{nome} = {v} precisa ser positivo e múltiplo do tick {self.tick}")
        if not self.corpo < self.continuacao < self.reversao:
            raise ValueError("exige corpo < continuação < reversão")


RENKO_WIN_15R = ParametrosRenko(corpo=70.0, continuacao=75.0, reversao=145.0, tick=5.0)

COLUNAS = ["direcao", "abertura", "fechamento", "tick", "tempo", "preco_negocio"]


def construir(precos, tempos, p: ParametrosRenko = RENKO_WIN_15R, ancora: float | None = None
              ) -> pd.DataFrame:
    """Boxes a partir de negócios em sequência. Só olha o passado: o box i depende apenas
    dos negócios até `tick` (inclusive)."""
    precos = np.asarray(precos, dtype=float)
    tempos = np.asarray(tempos)
    if len(precos) != len(tempos):
        raise ValueError("precos e tempos com tamanhos diferentes")
    linhas: list[tuple] = []
    if len(precos) == 0:
        return pd.DataFrame(linhas, columns=COLUNAS)
    ref = float(precos[0] if ancora is None else ancora)  # "fechamento" virtual inicial
    d = 0
    for k, x in enumerate(precos):
        while True:
            if d >= 0 and x >= ref + p.continuacao:
                ref, d = ref + p.continuacao, 1
            elif d <= 0 and x <= ref - p.continuacao:
                ref, d = ref - p.continuacao, -1
            elif d == 1 and x <= ref - p.reversao:
                ref, d = ref - p.reversao, -1
            elif d == -1 and x >= ref + p.reversao:
                ref, d = ref + p.reversao, 1
            else:
                break
            linhas.append((d, ref - d * p.corpo, ref, k, tempos[k], x))
    b = pd.DataFrame(linhas, columns=COLUNAS)
    return b.astype({"direcao": np.int8, "abertura": float, "fechamento": float, "tick": np.int64,
                     "preco_negocio": float})


def entrada_apos_alerta(boxes: pd.DataFrame, tempos, precos, i_alerta: int, boxes_depois: int = 2
                        ) -> dict | None:
    """Momento da entrada: fecha o `boxes_depois`-ésimo box completo depois do box de alerta e
    a entrada é simulada no negócio seguinte ao que completou esse box. Sem negócio seguinte
    (ou sem boxes suficientes), não há entrada."""
    j = i_alerta + boxes_depois
    if j >= len(boxes):
        return None
    k = int(boxes["tick"].iloc[j])
    if k + 1 >= len(precos):
        return None
    return {
        "tempo_alerta": boxes["tempo"].iloc[i_alerta],
        "tick_confirmacao": k,
        "tempo_confirmacao": boxes["tempo"].iloc[j],
        "tick_entrada": k + 1,
        "tempo_entrada": tempos[k + 1],
        "preco_entrada": float(precos[k + 1]),
    }


def _recusar_reserva(df: pd.DataFrame, criterios: Path | None) -> None:
    """Olha só a coluna de data (nenhum preço é convertido) e recusa qualquer linha dentro
    da reserva: de `reserva_inicio` até `reserva_fim`, inclusive."""
    from .conferencia import CRITERIOS, fim_reserva, inicio_reserva
    c = Path(criterios or CRITERIOS)
    ini = inicio_reserva(c).replace(tzinfo=None)
    fim = fim_reserva(c)
    fim = pd.Timestamp.max if fim is None else fim.replace(tzinfo=None)
    dias = pd.to_datetime(df["DATE"], format="%Y.%m.%d", errors="coerce")
    if ((dias >= ini) & (dias < fim)).any():
        raise ValueError("o arquivo tem dias dentro do período reservado; exporte outra data")


def _ler_texto(caminho: Path) -> str:
    bruto = Path(caminho).read_bytes()
    if bruto[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return bruto.decode("utf-16")
    return bruto.decode("utf-8-sig")


def ler_ticks_mt5(caminho, criterios: Path | None = None) -> pd.DataFrame:
    """Ticks exportados do MT5 (Ctrl+U → Ticks → Exportar). Mantém só negócios (LAST e
    VOLUME preenchidos), na ordem do arquivo; `seq` é a linha original. Horário de Brasília,
    como o MT5 da XP exporta. Recusa arquivo com tempo voltando e arquivo que toque o
    período reservado de `criterios.toml`."""
    from io import StringIO
    df = pd.read_csv(StringIO(_ler_texto(caminho)), sep="\t", dtype=str)
    df.columns = [c.strip("<>").upper() for c in df.columns]
    df["seq"] = np.arange(len(df))
    last = pd.to_numeric(df["LAST"], errors="coerce")
    vol = pd.to_numeric(df["VOLUME"], errors="coerce")
    neg = df[last.notna() & (vol > 0)].copy()
    neg["tempo"] = pd.to_datetime(neg["DATE"] + " " + neg["TIME"], format="%Y.%m.%d %H:%M:%S.%f")
    neg["preco"] = last[neg.index].astype(float)
    neg["volume"] = vol[neg.index].astype(float)
    if (neg["tempo"].diff().dt.total_seconds() < 0).any():
        raise ValueError("ticks fora de ordem no arquivo")
    _recusar_reserva(df, criterios)
    return neg[["seq", "tempo", "preco", "volume"]].reset_index(drop=True)


def conferir_pregao(ticks: pd.DataFrame, alerta: str | None = None, ancora: float | None = None,
                    p: ParametrosRenko = RENKO_WIN_15R) -> tuple[pd.DataFrame, dict | None]:
    """Primeira conferência com dados reais: boxes de um pregão e, dado o horário do box
    branco visto no Profit (HH:MM:SS), o fechamento do 2º box depois dele e o primeiro negócio
    em que seria possível entrar. O box de alerta é o último completado até esse horário.
    PENDENTE: se o horário mostrado pelo Profit é o de abertura ou o de fechamento do box."""
    dias = ticks["tempo"].dt.normalize().unique()
    if len(dias) != 1:
        raise ValueError(f"use um único pregão por arquivo (encontrei {len(dias)} dias)")
    precos = ticks["preco"].to_numpy(float)
    tempos = ticks["tempo"].to_numpy()
    b = construir(precos, tempos, p, ancora=ancora)
    if alerta is None:
        return b, None
    t = pd.Timestamp(dias[0]) + pd.Timedelta(alerta)
    antes = np.flatnonzero(b["tempo"].to_numpy() <= np.datetime64(t))
    if len(antes) == 0:
        return b, {"erro": f"nenhum box completo até {alerta}"}
    i = int(antes[-1])
    e = entrada_apos_alerta(b, tempos, precos, i)
    return b, {"i_alerta": i, **(e or {"erro": "sem boxes ou negócio seguinte no pregão"})}
