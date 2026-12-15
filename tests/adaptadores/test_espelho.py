import sqlite3

import pytest
from ia_auditada import banco

from norma.adaptadores import db, espelho
from norma.dominio.erros import EntradaInvalida

LINHA = {
    "documento_id": "D001",
    "ciclo": 1,
    "versao_leitor": "dit-base-rvlcdip",
    "analisado_em": "2026-11-23T10:00:00",
    "tipo_previsto": "budget",
    "confianca": 0.93,
    "semana": 48,
    "versao_motor": "confianca-v1",
    "veredito": "aceito_auto",
    "limiar_vigente": "aceite>=0.90;recusa<0.60",
    "decidido_em": "2026-11-23T10:00:01",
    "orientacao": None,
}


@pytest.fixture
def ia(tmp_path):
    caminho = tmp_path / "ia.db"
    outra = {**LINHA, "documento_id": "D002", "veredito": "recusado_auto"}
    banco.gravar([LINHA, outra], str(caminho))
    db.criar_esquema()
    return str(caminho)


def test_congela_a_semana_com_hash(ia):
    resumo = espelho.ingerir_semana(48, ia)
    assert resumo.n_linhas == 2
    assert len(resumo.hash_lote) == 64


def test_semana_inexistente_e_recusada(ia):
    with pytest.raises(EntradaInvalida, match="nao existe no banco da IA"):
        espelho.ingerir_semana(99, ia)


def test_ingerir_duas_vezes_nao_duplica(ia):
    primeiro = espelho.ingerir_semana(48, ia)
    segundo = espelho.ingerir_semana(48, ia)
    assert primeiro.hash_lote == segundo.hash_lote


def test_o_hash_muda_quando_a_origem_muda(ia):
    antes = espelho.ingerir_semana(48, ia)
    with sqlite3.connect(ia) as con:
        con.execute("UPDATE analise SET confianca = 0.10 WHERE documento_id = 'D001'")
    depois = espelho.ingerir_semana(48, ia)
    assert antes.hash_lote != depois.hash_lote


def test_a_ingestao_nunca_escreve_na_origem(ia):
    antes = sqlite3.connect(ia).execute("SELECT count(*) FROM analise").fetchone()[0]
    espelho.ingerir_semana(48, ia)
    depois = sqlite3.connect(ia).execute("SELECT count(*) FROM analise").fetchone()[0]
    assert antes == depois == 2
