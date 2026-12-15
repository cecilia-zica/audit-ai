"""Creating the schema also adds the columns that appeared since the last run.

`create_all` never touches a table that already exists, so on SQLite an old table
silently stays without a new column and the failure only shows up at the first
insert, far from the cause.
"""

from sqlalchemy import text

from norma.adaptadores import db


def _colunas(tabela: str) -> set[str]:
    with db.sessao() as s:
        return {linha[1] for linha in s.execute(text(f"PRAGMA table_info({tabela})"))}


def test_a_coluna_que_faltava_aparece(banco: None) -> None:
    with db.sessao() as s:
        s.execute(text("DROP TABLE amostra"))
        s.execute(
            text(
                "CREATE TABLE amostra ("
                "id INTEGER PRIMARY KEY, lote_id INTEGER, documento_id TEXT, semana INTEGER,"
                "tipo TEXT, braco TEXT, peso REAL, fpc REAL, n_populacao_estrato INTEGER,"
                "n_amostra_estrato INTEGER, ordem INTEGER)"
            )
        )
    assert "responsavel" not in _colunas("amostra")

    db.criar_esquema()
    assert "responsavel" in _colunas("amostra")


def test_a_coluna_nova_chega_com_o_padrao_da_tabela(banco: None) -> None:
    with db.sessao() as s:
        s.execute(text("DROP TABLE amostra"))
        s.execute(
            text(
                "CREATE TABLE amostra ("
                "id INTEGER PRIMARY KEY, lote_id INTEGER, documento_id TEXT, semana INTEGER,"
                "tipo TEXT, braco TEXT, peso REAL, fpc REAL, n_populacao_estrato INTEGER,"
                "n_amostra_estrato INTEGER, ordem INTEGER)"
            )
        )
        s.execute(
            text(
                "INSERT INTO amostra VALUES (1, 1, 'D1', 49, 'invoice', 'aceito_auto',"
                " 1.0, 1.0, 10, 5, 0)"
            )
        )

    db.criar_esquema()
    with db.sessao() as s:
        fase = s.execute(text("SELECT fase FROM amostra WHERE id = 1")).scalar_one()
    assert fase == "principal"


def test_a_linha_antiga_sobrevive_a_coluna_nova(banco: None) -> None:
    with db.sessao() as s:
        s.execute(text("DROP TABLE amostra"))
        s.execute(
            text(
                "CREATE TABLE amostra ("
                "id INTEGER PRIMARY KEY, lote_id INTEGER, documento_id TEXT, semana INTEGER,"
                "tipo TEXT, braco TEXT, peso REAL, fpc REAL, n_populacao_estrato INTEGER,"
                "n_amostra_estrato INTEGER, ordem INTEGER)"
            )
        )
        s.execute(
            text(
                "INSERT INTO amostra VALUES (1, 1, 'D1', 49, 'invoice', 'aceito_auto',"
                " 1.0, 1.0, 10, 5, 0)"
            )
        )

    db.criar_esquema()
    with db.sessao() as s:
        documento = s.execute(text("SELECT documento_id FROM amostra WHERE id = 1")).scalar_one()
    assert documento == "D1"


def test_criar_o_esquema_duas_vezes_nao_muda_nada(banco: None) -> None:
    db.criar_esquema()
    antes = _colunas("amostra")
    db.criar_esquema()
    assert _colunas("amostra") == antes
