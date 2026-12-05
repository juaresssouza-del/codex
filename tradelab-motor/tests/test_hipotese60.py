"""Hipótese 60: filtro de tendência, médias, stop fixo, custos e conjunto de estratégias.

Só preços e sinais artificiais. Nenhum dado real e nenhum resultado financeiro.
"""
import numpy as np
import pandas as pd
import pytest

from motor import hipotese60 as h
from motor.renko import RENKO_WIN_15R, construir

A = 100_000.0


def boxes_de(caminho, ancora=A):
    """Boxes a partir de uma lista de preços de fechamento desejados (um negócio cada)."""
    p = np.asarray(caminho, dtype=float)
    return construir(p, np.arange(len(p)), RENKO_WIN_15R, ancora=ancora)


def zigue(subidas, descidas, ciclos, inicio=A):
    """Ondas: sobe `subidas` boxes, desce `descidas`, `ciclos` vezes (preços exatos nos níveis)."""
    precos, x = [], inicio
    for _ in range(ciclos):
        for _ in range(subidas):
            x += 75
            precos.append(x)
        x -= 145
        precos.append(x)
        for _ in range(descidas - 1):
            x -= 75
            precos.append(x)
        x += 145
        precos.append(x)
        x -= 75  # o box de reversão de alta já conta como 1 dos `subidas`
    return precos


# --- Médias exponenciais -----------------------------------------------------------------

def test_ema_semeada_pela_media_simples_e_sem_valor_antes():
    x = np.arange(1.0, 11.0)
    e = h.ema(x, 3)
    assert np.isnan(e[:2]).all()
    assert e[2] == pytest.approx(2.0)                    # média simples dos 3 primeiros
    assert e[3] == pytest.approx(2.0 + 0.5 * (4 - 2.0))  # alfa = 2/(3+1)


def test_ema_nao_usa_dado_futuro():
    rng = np.random.default_rng(3)
    x = rng.normal(size=300).cumsum()
    cheia = h.ema(x, 21)
    assert np.allclose(h.ema(x[:150], 21), cheia[:150], equal_nan=True)


# --- Topos e fundos (período 2, confirmação causal) --------------------------------------

def test_pivo_so_existe_depois_de_dois_boxes_posteriores():
    b = boxes_de([A + 75, A + 150, A + 225, A + 80, A + 5])  # 3 altas, 2 baixas
    t, f = h.pivos(b, periodo=2)
    # topo no box 2 (fecha 225), confirmado só no box 4
    assert t.loc[t["box"] == 2, "confirmado_em"].tolist() == [4]
    assert f.empty


def test_pivo_nao_confirmado_com_um_box_so():
    b = boxes_de([A + 75, A + 150, A + 225, A + 80])
    t, _ = h.pivos(b, periodo=2)
    assert t.empty


def test_tendencia_alta_baixa_e_indefinida():
    alta = boxes_de(zigue(subidas=4, descidas=2, ciclos=5))      # topos e fundos subindo
    baixa = boxes_de([2 * A - x for x in zigue(subidas=4, descidas=2, ciclos=5)])
    faixa = boxes_de(zigue(subidas=3, descidas=3, ciclos=5))     # topos e fundos iguais
    assert h.tendencia_estrutural(alta)[-1] == 1
    assert h.tendencia_estrutural(baixa)[-1] == -1
    assert h.tendencia_estrutural(faixa)[-1] == 0              # igualdade estrita bloqueia
    assert (h.tendencia_estrutural(alta)[:5] == 0).all()       # sem pivôs suficientes


def test_tendencia_e_simetrica():
    ida = zigue(subidas=4, descidas=2, ciclos=6)
    a, b = boxes_de(ida), boxes_de([2 * A - x for x in ida])
    assert (h.tendencia_estrutural(a) == -h.tendencia_estrutural(b)).all()


def test_tendencia_nao_usa_dado_futuro():
    caminho = zigue(subidas=4, descidas=2, ciclos=8)
    cheio = h.tendencia_estrutural(boxes_de(caminho))
    for corte in (20, 33, 47):
        parcial = boxes_de(caminho[:corte])
        assert (h.tendencia_estrutural(parcial) == cheio[:len(parcial)]).all()


# --- Alinhamento das médias (variante) ---------------------------------------------------

def test_alinhamento_exige_todas_as_desigualdades():
    f = np.array([10.0, 11, 12, 13])
    e21 = np.array([9.0, 9.5, 10, 10.5])
    e89 = np.array([8.0, 8.1, 8.2, 8.3])
    assert h.alinhamento_medias(f, e21, e89).tolist() == [0, 1, 1, 1]   # 1º sem anterior
    e89_cai = e89.copy()
    e89_cai[3] = 8.1                                                     # 89 caindo
    assert h.alinhamento_medias(f, e21, e89_cai)[3] == 0
    assert h.alinhamento_medias(-f, -e21, -e89).tolist() == [0, -1, -1, -1]


def test_alinhamento_empate_ou_sem_historico_bloqueia():
    f = np.array([10.0, 11, 12])
    e21 = np.array([np.nan, 9.5, 9.5])     # 21 parada no último box
    e89 = np.array([8.0, 8.1, 8.2])
    assert h.alinhamento_medias(f, e21, e89).tolist() == [0, 0, 0]


# --- Stop fixo de 100 pontos, negócio a negócio ------------------------------------------

def _ticks(precos, inicio="2026-06-10 10:00:00", passo_s=1):
    t = pd.Timestamp(inicio) + pd.to_timedelta(np.arange(len(precos)) * passo_s, unit="s")
    return np.asarray(t), np.asarray(precos, dtype=float)


def test_stop_compra_dispara_ao_atingir_o_nivel():
    tempos, precos = _ticks([A, A - 50, A - 99, A - 100, A - 200])
    s = h.simular_saida(tempos, precos, i_entrada=0, lado=1)
    assert (s["i_saida"], s["preco_saida"], s["motivo"]) == (3, A - 100, "stop")


def test_stop_venda_atravessando_sai_no_negocio_efetivo():
    tempos, precos = _ticks([A, A + 60, A + 130, A + 10])        # salto de 60 para 130
    s = h.simular_saida(tempos, precos, i_entrada=0, lado=-1)
    assert (s["i_saida"], s["preco_saida"], s["motivo"]) == (2, A + 130, "stop")


def test_stop_nao_espera_o_box_fechar():
    # cair 100 não forma box de baixa (precisa de 145), mas o stop sai
    tempos, precos = _ticks([A, A + 75, A + 76, A - 24])
    s = h.simular_saida(tempos, precos, i_entrada=2, lado=1)
    assert s["motivo"] == "stop" and s["preco_saida"] == A - 24


def test_zeragem_18h_sem_stop():
    tempos, precos = _ticks([A, A + 10, A + 20, A + 30], inicio="2026-06-10 17:59:58")
    s = h.simular_saida(tempos, precos, i_entrada=0, lado=1)
    assert (s["i_saida"], s["motivo"]) == (2, "zeragem 18h00")


def test_sem_negocio_depois_fecha_no_ultimo():
    tempos, precos = _ticks([A, A + 10])
    assert h.simular_saida(tempos, precos, i_entrada=0, lado=1)["motivo"] == "fim dos dados"


def test_custos_nas_duas_pontas_e_slippage_uma_vez():
    r = h.resultado(entrada=A, saida=A + 100, lado=1, contratos=1)
    # 100 pontos − 2 ticks de slippage (1 por lado) = 90 pontos × R$ 0,20 − 2 × R$ 1,35
    assert r["pontos_brutos"] == 100
    assert r["liquido"] == pytest.approx(90 * 0.20 - 2 * 1.35)
    r2 = h.resultado(entrada=A, saida=A - 100, lado=-1, contratos=2)
    assert r2["liquido"] == pytest.approx(2 * (90 * 0.20 - 2 * 1.35))


# --- Conjunto de estratégias: uma posição por vez ----------------------------------------

def _op(est, ini, fim, lado, res=10.0):
    return {"estrategia": est, "entrada": pd.Timestamp(f"2026-06-10 {ini}"),
            "saida": pd.Timestamp(f"2026-06-10 {fim}"), "lado": lado, "liquido": res}


PRIOR = ("forca", "aceleracao", "renko")


def test_conjunto_bloqueia_quem_chega_com_posicao_aberta():
    ops = pd.DataFrame([_op("aceleracao", "10:00", "10:30", 1), _op("forca", "10:10", "10:20", 1)])
    aceitas, bloq = h.conjunto(ops, PRIOR)
    assert aceitas["estrategia"].tolist() == ["aceleracao"]
    assert bloq["motivo"].tolist() == ["posição ocupada"]


def test_conjunto_simultaneos_mesma_direcao_contam_uma_entrada_por_prioridade():
    ops = pd.DataFrame([_op("renko", "10:01", "10:30", 1), _op("forca", "10:00", "10:20", 1)])
    aceitas, bloq = h.conjunto(ops, PRIOR)
    assert aceitas["estrategia"].tolist() == ["forca"]
    assert bloq["motivo"].tolist() == ["coincidente"]


def test_conjunto_simultaneos_opostos_ficam_de_fora():
    ops = pd.DataFrame([_op("forca", "10:00", "10:20", 1), _op("renko", "10:03", "10:30", -1),
                        _op("aceleracao", "11:00", "11:30", -1)])
    aceitas, bloq = h.conjunto(ops, PRIOR)
    assert aceitas["estrategia"].tolist() == ["aceleracao"]
    assert sorted(bloq["motivo"]) == ["oposto simultâneo", "oposto simultâneo"]


def test_conjunto_entrada_no_instante_da_saida_e_permitida():
    ops = pd.DataFrame([_op("forca", "10:00", "10:20", 1), _op("forca", "10:20", "10:40", -1)])
    aceitas, bloq = h.conjunto(ops, PRIOR)
    assert len(aceitas) == 2 and bloq.empty


def test_conjunto_sem_renko_e_o_mesmo_que_ignorar_as_operacoes_dele():
    base = [_op("forca", "10:00", "10:20", 1), _op("aceleracao", "10:40", "11:00", -1)]
    com = pd.DataFrame(base + [_op("renko", "10:25", "10:35", 1)])
    sem = pd.DataFrame(base)
    a_com, _ = h.conjunto(com, PRIOR)
    a_sem, _ = h.conjunto(sem, PRIOR)
    assert len(a_com) == 3 and len(a_sem) == 2


# --- Métricas ----------------------------------------------------------------------------

def test_metricas_ganhos_perdas_empates_e_pior_queda():
    ops = pd.DataFrame({"liquido": [10.0, -4.0, -8.0, 20.0, -3.0],
                        "pontos_brutos": [60, -10, -30, 110, 0]})
    m = h.metricas(ops)
    assert (m["operacoes"], m["ganhos"], m["perdas"], m["empates"]) == (5, 2, 2, 1)
    assert m["acerto_pct"] == pytest.approx(40.0)
    assert m["liquido"] == pytest.approx(15.0)
    assert m["fator_lucro"] == pytest.approx(30 / 15)
    assert m["pior_queda"] == pytest.approx(12.0)   # de +10 para −2


# --- MACD e saídas do Renko (1 e 2 contratos) --------------------------------------------

def test_histograma_macd_e_media_de_9():
    x = np.linspace(100, 200, 120)
    hist, m9 = h.macd_histograma(x, rapida=26, lenta=55, sinal=9, media_hist=9)
    assert np.isnan(hist[:55 + 9 - 3]).all() and not np.isnan(hist[-1])
    assert np.isnan(m9[: np.flatnonzero(~np.isnan(hist))[0] + 8]).all()
    assert np.allclose(h.macd_histograma(x[:90])[0], hist[:90], equal_nan=True)  # sem futuro


def test_confirmacao_macd_compra_e_venda():
    hist = np.array([np.nan, -5, 2, 6, 8])
    m9 = np.array([np.nan, 0, 3, 4, 9])
    # alerta no box 1; avaliação no box 3: cruzou para cima da média no box 3 e está > 0
    assert h.confirma_macd(hist, m9, i_alerta=1, lado=1)
    assert not h.confirma_macd(hist, m9, i_alerta=2, lado=1)       # box 4: abaixo da média
    assert h.confirma_macd(-hist, -m9, i_alerta=1, lado=-1)
    assert not h.confirma_macd(hist, m9, i_alerta=1, lado=-1)


def _cenario(hist, m9, ticks_por_box=2, lado=1, contratos=1, precos=None, inicio="10:00:00"):
    """Um box completado a cada `ticks_por_box` negócios; entrada no negócio 0."""
    n = len(hist) * ticks_por_box + 1
    precos = np.full(n, A) if precos is None else np.asarray(precos, dtype=float)
    tempos = np.asarray(pd.Timestamp(f"2026-06-10 {inicio}") + pd.to_timedelta(np.arange(n), unit="s"))
    tick_box = np.arange(1, len(hist) + 1) * ticks_por_box - 1
    return h.gerenciar_renko(tempos, precos, i_entrada=0, lado=lado, contratos=contratos,
                             tick_box=tick_box, hist=np.asarray(hist, float), m9=np.asarray(m9, float))


def test_um_contrato_sai_so_ao_perder_25():
    hist = [30, 28, 26, 25, 24]       # toca 25 (não é passagem) e só depois perde
    m9 = [10, 29, 27, 26, 30]         # cruza a média 9 para baixo no box 1: ignorado com 1
    s = _cenario(hist, m9)
    assert [(x["motivo"], x["quantidade"]) for x in s] == [("nível 25", 1)]
    assert s[0]["i_saida"] == (4 + 1) * 2 - 1 + 1   # negócio seguinte ao box 4


def test_dois_contratos_parcial_na_media_9_e_saldo_no_25():
    hist = [30, 28, 26, 24]
    m9 = [10, 29, 20, 20]
    s = _cenario(hist, m9, contratos=2)
    assert [(x["motivo"], x["quantidade"]) for x in s] == [("média 9", 1), ("nível 25", 1)]


def test_parcial_so_uma_vez():
    hist = [30, 28, 31, 29, 24]
    m9 = [10, 29, 30, 30, 20]         # cruza para baixo duas vezes
    s = _cenario(hist, m9, contratos=2)
    assert [x["motivo"] for x in s] == ["média 9", "nível 25"]


def test_media_9_e_25_no_mesmo_box_zera_so_o_aberto():
    s = _cenario([30, 24], [10, 26], contratos=2)
    assert [(x["motivo"], x["quantidade"]) for x in s] == [("nível 25", 2)]


def test_venda_espelhada():
    s = _cenario([-30, -28, -24], [-10, -29, -20], lado=-1, contratos=2)
    assert [(x["motivo"], x["quantidade"]) for x in s] == [("média 9", 1), ("nível 25", 1)]


def test_stop_protege_o_saldo_depois_da_parcial():
    precos = [A, A, A, A, A + 20, A - 100, A]
    s = _cenario([30, 28, 27], [10, 29, 28], contratos=2, precos=precos)
    assert [(x["motivo"], x["quantidade"], x["preco_saida"]) for x in s] == \
        [("média 9", 1, A + 20), ("stop", 1, A - 100)]


def test_stop_antes_de_qualquer_box():
    precos = [A, A - 130, A, A, A]
    s = _cenario([30, 20], [10, 26], contratos=2, precos=precos)
    assert [(x["motivo"], x["quantidade"], x["preco_saida"]) for x in s] == [("stop", 2, A - 130)]


def test_zeragem_de_horario_com_saldo():
    s = _cenario([30, 29], [10, 9], contratos=2, inicio="17:59:57")
    assert [(x["motivo"], x["quantidade"]) for x in s] == [("zeragem 18h00", 2)]
