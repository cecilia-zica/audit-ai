import pytest
from pydantic import ValidationError

from norma.adaptadores.contrato_entrada import ContratoPredicao

BASE = {
    "doc_id": "D00001",
    "link": "/documentos/D00001",
    "versao_leitor": "dit-base-rvlcdip",
    "versao_motor": "confianca-v1",
    "previsto_em": "2026-11-23T10:42:00",
    "saida": "invoice",
    "decisao": "aceito_auto",
    "confianca": 0.93,
    "previsao_sombra": "invoice",
    "limiar_vigente": "aceite>=0.90;recusa<0.60",
    "semana": 48,
}


def test_contrato_valido_passa():
    assert ContratoPredicao(**BASE).saida == "invoice"


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValidationError, match="tipo desconhecido"):
        ContratoPredicao(**{**BASE, "saida": "handwritten"})


def test_confianca_fora_de_zero_um_e_recusada():
    with pytest.raises(ValidationError):
        ContratoPredicao(**{**BASE, "confianca": 1.4})
