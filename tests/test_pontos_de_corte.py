import pytest
from ia_auditada.pontos_de_corte import PONTO_PADRAO


@pytest.mark.parametrize(
    ("confianca", "esperado"),
    [
        (0.99, "aceito_auto"),
        (0.90, "aceito_auto"),
        (0.75, "revisao_humana"),
        (0.60, "revisao_humana"),
        (0.59, "recusado_auto"),
        (0.01, "recusado_auto"),
    ],
)
def test_ponto_de_operacao_separa_os_tres_bracos(confianca, esperado):
    assert PONTO_PADRAO.braco(confianca) == esperado
