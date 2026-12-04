"""Construtor de Renko no padrão informado do Profit (hipótese 60), só com preços artificiais.

WIN 15R: corpo 70 pontos, continuação 75 a partir do fechamento anterior, reversão 145 a
partir do fechamento anterior. Nenhum dado real é usado aqui.
"""
import numpy as np
import pandas as pd
import pytest

from motor import renko
from motor.renko import ParametrosRenko, RENKO_WIN_15R, construir, entrada_apos_alerta

A = 100_000.0  # âncora artificial


def caixas(precos, ancora=A, p=RENKO_WIN_15R):
    precos = np.asarray(precos, dtype=float)
    tempos = np.arange(len(precos), dtype=np.int64)
    return construir(precos, tempos, p, ancora=ancora)


def tuplas(b):
    return list(zip(b["direcao"], b["abertura"], b["fechamento"], b["tick"]))


# --- Os três casos pedidos ---------------------------------------------------------------

def test_caso1_corpo_de_70_pontos():
    b = caixas([A, A + 70, A + 74, A + 75])
    assert tuplas(b) == [(1, A + 5, A + 75, 3)]          # 74 não basta; 75 forma o box
    assert (b["fechamento"] - b["abertura"]).abs().tolist() == [70.0]


def test_caso2_continuacao_75_do_fechamento_anterior():
    b = caixas([A + 75, A + 145, A + 149, A + 150])
    assert tuplas(b) == [(1, A + 5, A + 75, 0), (1, A + 80, A + 150, 3)]
    # nova abertura fica 1 tick acima do fechamento anterior
    assert b["abertura"].iloc[1] - b["fechamento"].iloc[0] == 5.0


def test_caso3_reversao_145_do_fechamento_anterior():
    # sobe até 100.150 (box aberto em 100.080) e volta
    b = caixas([A + 75, A + 150, A + 10, A + 6, A + 5])
    assert tuplas(b) == [(1, A + 5, A + 75, 0), (1, A + 80, A + 150, 1), (-1, A + 75, A + 5, 4)]
    # 150 − 145 = 5: o box de baixa abre 1 tick abaixo da abertura do último box de alta
    assert b["abertura"].iloc[2] == b["abertura"].iloc[1] - 5
    assert abs(b["fechamento"].iloc[2] - b["abertura"].iloc[2]) == 70


# --- Propriedades ------------------------------------------------------------------------

def test_reversao_nao_dispara_com_movimento_de_continuacao():
    # depois de um box de alta, cair 75 (ou até 140) não forma box de baixa
    b = caixas([A + 75, A + 75 - 75, A + 75 - 140])
    assert len(b) == 1


def test_simetria_alta_e_baixa():
    sobe = [A, A + 75, A + 150, A + 5, A - 70, A + 80]
    desce = [2 * A - x for x in sobe]
    bs, bd = caixas(sobe), caixas(desce)
    assert len(bs) == len(bd) > 2
    assert (bs["direcao"] == -bd["direcao"]).all()
    assert np.allclose(bs["abertura"], 2 * A - bd["abertura"])
    assert np.allclose(bs["fechamento"], 2 * A - bd["fechamento"])
    assert (bs["tick"] == bd["tick"]).all()


def test_salto_em_um_negocio_gera_varios_boxes_no_mesmo_tick():
    b = caixas([A, A + 300])
    assert b["fechamento"].tolist() == [A + 75, A + 150, A + 225, A + 300]
    assert b["tick"].tolist() == [1, 1, 1, 1]


def test_salto_de_reversao_continua_na_nova_direcao():
    b = caixas([A + 75, A + 75 - 145 - 75])  # reverte e já anda mais um box
    assert tuplas(b)[1:] == [(-1, A, A - 70, 1), (-1, A - 75, A - 145, 1)]


def test_sem_dado_futuro_prefixo_gera_prefixo():
    rng = np.random.default_rng(7)
    precos = A + np.cumsum(rng.choice([-5.0, 0.0, 5.0], size=4_000))
    tempos = np.arange(len(precos), dtype=np.int64)
    cheio = construir(precos, tempos, RENKO_WIN_15R, ancora=A)
    for corte in (500, 1_777, 3_001):
        parcial = construir(precos[:corte], tempos[:corte], RENKO_WIN_15R, ancora=A)
        esperado = cheio[cheio["tick"] < corte].reset_index(drop=True)
        pd.testing.assert_frame_equal(parcial, esperado)


def test_corpos_sempre_70_e_continuidade():
    rng = np.random.default_rng(11)
    precos = A + np.cumsum(rng.choice([-15.0, -5.0, 5.0, 15.0], size=6_000))
    b = construir(precos, np.arange(len(precos)), RENKO_WIN_15R, ancora=A)
    assert len(b) > 20
    assert ((b["fechamento"] - b["abertura"]) * b["direcao"] == 70).all()
    mesma = b["direcao"].values[1:] == b["direcao"].values[:-1]
    passo = np.diff(b["fechamento"].values) * b["direcao"].values[1:]
    assert (passo[mesma] == 75).all()      # continuação: 75 do fechamento anterior
    assert (passo[~mesma] == 145).all()    # reversão: 145 do fechamento anterior


def test_ancora_padrao_e_o_primeiro_negocio():
    precos = np.array([A + 3, A + 78])
    b = construir(precos, np.arange(2), RENKO_WIN_15R)
    assert b["fechamento"].tolist() == [A + 78]


def test_parametros_fora_do_tick_sao_recusados():
    with pytest.raises(ValueError):
        ParametrosRenko(corpo=72, continuacao=75, reversao=145, tick=5)
    with pytest.raises(ValueError):
        ParametrosRenko(corpo=70, continuacao=60, reversao=145, tick=5)


# --- Momento da entrada ------------------------------------------------------------------

def test_entrada_no_negocio_seguinte_ao_fechamento_do_segundo_box():
    precos = np.array([A, A + 75, A + 100, A + 150, A + 160, A + 225, A + 230, A + 235])
    tempos = np.arange(len(precos), dtype=np.int64) * 1_000
    b = construir(precos, tempos, RENKO_WIN_15R, ancora=A)
    e = entrada_apos_alerta(b, tempos, precos, i_alerta=0)
    assert e["tempo_alerta"] == 1_000
    assert e["tempo_confirmacao"] == 5_000                 # 2º box completo depois do alerta
    assert (e["tick_entrada"], e["tempo_entrada"], e["preco_entrada"]) == (6, 6_000, A + 230)


def test_entrada_quando_os_dois_boxes_fecham_no_mesmo_negocio():
    precos = np.array([A, A + 75, A + 225, A + 220])
    tempos = np.arange(4, dtype=np.int64)
    b = construir(precos, tempos, RENKO_WIN_15R, ancora=A)
    e = entrada_apos_alerta(b, tempos, precos, i_alerta=0)
    assert e["tick_confirmacao"] == 2 and e["preco_entrada"] == A + 220


def test_sem_negocio_depois_nao_ha_entrada():
    precos = np.array([A, A + 75, A + 150, A + 225])
    b = construir(precos, np.arange(4), RENKO_WIN_15R, ancora=A)
    assert entrada_apos_alerta(b, np.arange(4), precos, i_alerta=0) is None
    assert entrada_apos_alerta(b, np.arange(4), precos, i_alerta=2) is None  # faltam boxes


# --- Leitura dos ticks exportados do MT5 -------------------------------------------------

def test_ler_ticks_mt5_mantem_so_negocios_em_ordem(tmp_path):
    txt = (
        "<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n"
        "2026.06.10\t09:00:00.120\t130000\t130005\t\t\t6\n"          # só cotação
        "2026.06.10\t09:00:00.250\t\t\t130005\t3\t56\n"              # negócio
        "2026.06.10\t09:00:00.250\t\t\t130010\t1\t88\n"              # negócio, mesmo ms
        "2026.06.10\t09:00:01.000\t130005\t130010\t\t\t6\n"
    )
    f = tmp_path / "ticks.csv"
    f.write_text(txt, encoding="utf-16")
    t = renko.ler_ticks_mt5(f)
    assert t["preco"].tolist() == [130005.0, 130010.0]
    assert t["volume"].tolist() == [3.0, 1.0]
    assert t["seq"].tolist() == [1, 2]
    assert str(t["tempo"].iloc[0]) == "2026-06-10 09:00:00.250000"


def test_ler_ticks_recusa_tempo_fora_de_ordem(tmp_path):
    txt = ("<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n"
           "2026.06.10\t09:00:02.000\t\t\t130005\t1\t56\n"
           "2026.06.10\t09:00:01.000\t\t\t130010\t1\t56\n")
    f = tmp_path / "ticks.csv"
    f.write_text(txt, encoding="utf-8")
    with pytest.raises(ValueError):
        renko.ler_ticks_mt5(f)


def test_ler_ticks_recusa_periodo_reservado(tmp_path):
    txt = ("<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n"
           "2026.08.10\t09:00:01.000\t\t\t130010\t1\t56\n")
    f = tmp_path / "ticks.csv"
    f.write_text(txt, encoding="utf-8")
    with pytest.raises(ValueError, match="reservado"):
        renko.ler_ticks_mt5(f)


def test_ler_ticks_aceita_dados_novos_depois_da_reserva(tmp_path):
    txt = ("<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n"
           "2026.11.11\t09:00:01.000\t\t\t130010\t1\t56\n")
    f = tmp_path / "ticks.csv"
    f.write_text(txt, encoding="utf-8")
    assert len(renko.ler_ticks_mt5(f)) == 1


def test_comando_renko_b3_confere_um_pregao(tmp_path, capsys):
    from motor.__main__ import main
    linhas = ["<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>"]
    precos = [130000, 130075, 130100, 130150, 130160, 130225, 130230]
    for s, x in enumerate(precos):
        linhas.append(f"2026.06.10\t10:00:{s:02d}.000\t\t\t{x}\t1\t56")
    f = tmp_path / "t.csv"
    f.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    main(["renko-b3", "--ticks", str(f), "--alerta", "10:00:01", "--saida", str(tmp_path)])
    out = capsys.readouterr().out
    assert "2026-06-10 10:00:05" in out and "a 130230" in out
    assert (tmp_path / "renko-20260610.csv").exists()


def test_conferencia_recusa_mais_de_um_pregao():
    t = pd.DataFrame({"tempo": pd.to_datetime(["2026-06-10 10:00", "2026-06-11 10:00"]),
                      "preco": [1.0, 2.0]})
    with pytest.raises(ValueError, match="único pregão"):
        renko.conferir_pregao(t)
