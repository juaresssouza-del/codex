"""Hipótese 60 — controles no M5 real (força 5 min e aceleração 15 min), parâmetros
congelados do robô, 1 contrato, custo de robô XP + 1 tick, período de desenvolvimento.

Uso: python b3/scripts/h60_controles.py   (a partir de tradelab-motor/)
Grava as operações em resultados/h60/ (fora do Git) e imprime as métricas.
"""
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import motor.__main__ as cli  # noqa: E402
from motor import hipotese60 as h, validacao  # noqa: E402
from motor.estrategias import ESTRATEGIAS  # noqa: E402

CONTROLES = {
    # nome: (estratégia, intervalo, parâmetros, stop %, flags extras)
    "forca": ("forca", "5m", ["periodo=20", "k=3"], "0.5", []),
    "aceleracao": ("canal_aceleracao", "15m", ["n=40", "r2=0.5"], "2",
                   ["--indicador-continuo", "--ajustar-vencimento"]),
}


def rodar(nome):
    est, intervalo, params, stop, extras = CONTROLES[nome]
    capt = {}

    def captura(a):
        e = ESTRATEGIAS[a.estrategia]
        p = cli._params(a, e)
        df, _ = cli._carregar(a)
        mercado = cli._mercado(a)
        r = validacao._exec(mercado)(df, e.sinais(df, **p), cli._risco(a), cli._custos(a), mercado,
                                     e.aquecimento(p))
        capt.update(df=df, r=r, p=p)

    cli.cmd_backtest = captura
    argv = ["backtest", "--contrato", "WIN", "--intervalo", intervalo, "--estrategia", est,
            "--pausas-conferidas", str(RAIZ / "b3/PAUSAS_CONFERIDAS.toml"),
            "--lado", "ambos", "--capital", "100000", "--risco", "100", "--exposicao", "100",
            "--max-contratos", "1", "--stop", stop, "--alvo", "0", "--de", "2021-11", "--ate", "2026-06"]
    for pr in params:
        argv += ["--param", pr]
    cli.main(argv + extras)
    ops = capt["r"].operacoes.copy()
    tz = "America/Sao_Paulo"
    out = pd.DataFrame({
        "estrategia": nome,
        "entrada": pd.to_datetime(ops["ts_entrada"], unit="ms", utc=True).dt.tz_convert(tz).dt.tz_localize(None),
        "saida": pd.to_datetime(ops["ts_saida"], unit="ms", utc=True).dt.tz_convert(tz).dt.tz_localize(None),
        "lado": ops["lado"].astype(int),
        "preco_entrada": ops["preco_entrada"], "preco_saida": ops["preco_saida"],
        "quantidade": ops["quantidade"], "motivo": ops["motivo"],
        "pontos_brutos": ops["lado"] * (ops["preco_saida"] - ops["preco_entrada"]),
        "liquido": ops["pnl"],
    })
    return out, capt["df"]


if __name__ == "__main__":
    destino = RAIZ / "resultados" / "h60"
    destino.mkdir(parents=True, exist_ok=True)
    todas = []
    for nome in CONTROLES:
        ops, df = rodar(nome)
        ops.to_csv(destino / f"controle_{nome}.csv", sep=";", index=False)
        todas.append(ops)
        print(nome, h.metricas(ops), ops["motivo"].value_counts().to_dict())
    juntas = pd.concat(todas, ignore_index=True)
    aceitas, bloq = h.conjunto(juntas, ("forca", "aceleracao", "renko"))
    aceitas.to_csv(destino / "conjunto_forca_aceleracao.csv", sep=";", index=False)
    bloq.to_csv(destino / "conjunto_bloqueadas.csv", sep=";", index=False)
    print("conjunto", h.metricas(aceitas), aceitas["estrategia"].value_counts().to_dict(),
          bloq["motivo"].value_counts().to_dict() if len(bloq) else {})
