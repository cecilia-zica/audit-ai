"""The week, end to end: draw, review blind, and only then reveal.

The use cases read the marts dbt builds, so the fixture creates the one they need
instead of running the whole transformation. That keeps the test fast and makes
the contract between the two layers explicit: this is the shape the application
expects, and if dbt stops producing it, these tests say so.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from norma.adaptadores import db
from norma.api import criar_app

CAMPOS_DA_IA = {"saida", "decisao", "confianca", "previsao_sombra", "tipo", "braco"}

MART = """
CREATE TABLE IF NOT EXISTS fct_documento_semana (
    documento_id TEXT, semana INTEGER, ciclo INTEGER, tipo TEXT, braco TEXT,
    confianca REAL, versao_leitor TEXT, versao_motor TEXT, limiar_vigente TEXT,
    orientacao TEXT, analisado_em TEXT, decidido_em TEXT, ingestao_id INTEGER
)
"""

TIPOS = ["budget", "invoice", "form", "memo", "letter", "resume"]


@pytest.fixture
def semana() -> None:
    """Build a 36-document week in the mart the application reads."""
    db.criar_esquema()
    with db.sessao() as s:
        s.execute(text(MART))
        s.execute(text("DELETE FROM fct_documento_semana"))
        s.execute(text("DELETE FROM amostra"))
        s.execute(text("DELETE FROM criterio_revisao"))
        s.execute(text("DELETE FROM revisao"))
        s.execute(text("DELETE FROM lote"))
        for i, tipo in enumerate(TIPOS * 6):
            aceito = i % 3 != 0
            s.execute(
                text(
                    "INSERT INTO fct_documento_semana VALUES "
                    "(:doc, 49, 1, :tipo, :braco, :conf, 'dit-base-rvlcdip', "
                    "'confianca-v1', 'aceite>=0.90;recusa<0.60', NULL, "
                    "'2026-11-30T10:00:00', '2026-11-30T10:00:01', 1)"
                ),
                {
                    "doc": f"D{i:03d}",
                    "tipo": tipo,
                    "braco": "aceito_auto" if aceito else "recusado_auto",
                    "conf": 0.95 if aceito else 0.40,
                },
            )


def test_a_fila_nunca_devolve_o_que_a_ia_disse(semana: None) -> None:
    with TestClient(criar_app()) as c:
        assert c.post("/jobs/semanal?semana=49&semente=1").status_code == 200
        itens = c.get("/semanas/49/fila").json()
        assert itens, "a fila deveria ter documentos"
        for item in itens:
            assert not CAMPOS_DA_IA & set(item)


def test_a_ia_so_aparece_depois_da_resposta(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=2")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        revelacao = c.post(
            f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone"
        ).json()
        assert CAMPOS_DA_IA & set(revelacao)


def test_revisao_repetida_da_409(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=3")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        enviar = f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone"
        assert c.post(enviar).status_code == 200
        assert c.post(enviar).status_code == 409


def test_tipo_fora_da_lista_da_400(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=4")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        r = c.post(f"/revisoes?amostra_id={amostra_id}&resposta=handwritten&autor=simone")
        assert r.status_code == 400


def test_sortear_duas_vezes_a_mesma_semana_da_400(semana: None) -> None:
    with TestClient(criar_app()) as c:
        assert c.post("/jobs/semanal?semana=49&semente=5").status_code == 200
        assert c.post("/jobs/semanal?semana=49&semente=5").status_code == 400


def test_a_mesma_semente_sorteia_os_mesmos_documentos(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=7")
        primeiro = [i["doc_id"] for i in c.get("/semanas/49/fila?limite=100").json()]

    with db.sessao() as s:
        s.execute(text("DELETE FROM amostra"))
        s.execute(text("DELETE FROM lote"))

    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=7")
        segundo = [i["doc_id"] for i in c.get("/semanas/49/fila?limite=100").json()]

    assert primeiro == segundo


def test_apagar_o_lote_libera_a_semana_para_novo_sorteio(semana: None) -> None:
    """Erasing a lot has to take the reviews with it, or the next draw inherits them."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=7")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone")

        apagado = c.delete("/semanas/49/lote")
        assert apagado.status_code == 200
        assert apagado.json()["revisoes_apagadas"] == 1

        # A semana volta a aceitar sorteio, que e o ponto do botao de ensaio.
        assert c.post("/jobs/semanal?semana=49&semente=8").status_code == 200
        with db.sessao() as s:
            assert s.execute(text("SELECT COUNT(*) FROM revisao")).scalar_one() == 0


def test_apagar_lote_de_semana_nao_sorteada_da_404(semana: None) -> None:
    with TestClient(criar_app()) as c:
        assert c.delete("/semanas/49/lote").status_code == 404


def test_a_serie_so_traz_semana_com_revisao(semana: None) -> None:
    """A week with no review is absent, never a zero: nothing was measured there."""
    with TestClient(criar_app()) as c:
        assert c.get("/metricas").json() == []

        c.post("/jobs/semanal?semana=49&semente=11")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone")

        serie = c.get("/metricas").json()
        assert [p["semana"] for p in serie] == [49]


def test_a_serie_respeita_o_intervalo_pedido(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=12")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone")

        assert c.get("/metricas?de=50").json() == []
        assert c.get("/metricas?ate=48").json() == []
        assert len(c.get("/metricas?de=49&ate=49").json()) == 1


def test_deriva_compara_o_perfil_de_duas_semanas(semana: None) -> None:
    with TestClient(criar_app()) as c:
        r = c.get("/semanas/49/deriva?contra=49")
        assert r.status_code == 200
        # A semana contra ela mesma nao move nada, entao nao ha deriva material.
        assert r.json()["material"] is False


def test_deriva_contra_semana_vazia_da_404(semana: None) -> None:
    with TestClient(criar_app()) as c:
        assert c.get("/semanas/49/deriva?contra=12").status_code == 404


def test_minhas_revisoes_so_traz_a_fatia_de_quem_pergunta(semana: None) -> None:
    """The slice is a rule of the measurement, so the list obeys it like the queue does."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=21")
        minha = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={minha}&resposta=budget&autor=simone")

        feitas = c.get("/semanas/49/minhas-revisoes?responsavel=simone").json()
        assert [f["amostra_id"] for f in feitas] == [minha]
        assert c.get("/semanas/49/minhas-revisoes?responsavel=djeizi").json() == []


def test_minhas_revisoes_nunca_repete_o_que_a_ia_disse(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=22")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone")

        for feita in c.get("/semanas/49/minhas-revisoes?responsavel=simone").json():
            assert not CAMPOS_DA_IA & set(feita)


def test_minhas_revisoes_numera_da_mais_recente_para_a_mais_antiga(semana: None) -> None:
    """The list reads newest first, so the oldest answer is number 1, not the last."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=23")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        assert len(fila) >= 3, "a fatia precisa de tres documentos para ordenar"
        for item in fila[:3]:
            c.post(f"/revisoes?amostra_id={item['amostra_id']}&resposta=budget&autor=simone")

        feitas = c.get("/semanas/49/minhas-revisoes?responsavel=simone").json()
        assert len(feitas) == 3
        # A mais recente encabeca a lista e leva o maior numero; a mais antiga leva 1.
        assert [f["posicao"] for f in feitas] == [3, 2, 1]


def test_revisores_mostra_cada_fatia_inclusive_a_que_nao_comecou(semana: None) -> None:
    """A week total of "95 de 95" hides one person finished and another at zero."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=31")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        c.post(f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone")

        revisores = c.get("/semanas/49/revisores").json()
        por_pessoa = {r["pessoa"]: r for r in revisores}
        assert set(por_pessoa) == {"ezequiel", "simone"}
        assert por_pessoa["simone"]["revisados"] == 1
        # Quem nao comecou aparece com zero, em vez de sumir da lista.
        assert por_pessoa["ezequiel"]["revisados"] == 0
        assert por_pessoa["ezequiel"]["atribuidos"] > 0


def test_a_revisao_grava_o_veredito_e_os_criterios(semana: None) -> None:
    """The checklist asks the reviewer for work, so it has to survive the request."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=41")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        criterios = c.get("/criterios").json()["budget"]

        r = c.post(
            f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone",
            json={
                "veredito": "nao_ok",
                "comentario": "Sem validade da proposta",
                "criterios": {criterios[0]: "ok", criterios[1]: "nao_ok"},
            },
        )
        assert r.status_code == 200
        with db.sessao() as s:
            assert s.execute(text("SELECT veredito FROM revisao")).scalar_one() == "nao_ok"
            assert s.execute(text("SELECT COUNT(*) FROM criterio_revisao")).scalar_one() == 2


def test_criterio_de_outro_tipo_e_recusado(semana: None) -> None:
    """Accepting a foreign criterion would add pears to apples in the aggregate."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=42")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        alheio = c.get("/criterios").json()["invoice"][0]

        r = c.post(
            f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone",
            json={"criterios": {alheio: "ok"}},
        )
        assert r.status_code == 400


def test_revisao_sem_criterio_continua_valida(semana: None) -> None:
    """A client that answers only the type is still a review, as it was before."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=43")
        amostra_id = c.get("/semanas/49/fila?responsavel=simone").json()[0]["amostra_id"]
        enviar = f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone"
        assert c.post(enviar).status_code == 200


def _responder(c: TestClient, amostra_id: int, criterios: dict[str, str], veredito: str) -> None:
    c.post(
        f"/revisoes?amostra_id={amostra_id}&resposta=budget&autor=simone",
        json={"veredito": veredito, "criterios": criterios},
    )


def test_criterios_da_semana_ordena_pelo_pior(semana: None) -> None:
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=51")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]
        assert len(fila) >= 2

        _responder(c, fila[0]["amostra_id"], {lista[0]: "nao_ok", lista[1]: "ok"}, "nao_ok")
        _responder(c, fila[1]["amostra_id"], {lista[0]: "nao_ok", lista[1]: "ok"}, "nao_ok")

        medidos = c.get("/semanas/49/criterios").json()
        pior = medidos[0]
        assert pior["criterio"] == lista[0]
        assert pior["n_revisado"] == 2
        assert pior["n_reprovado"] == 2
        # Taxa de amostra nunca aparece sem intervalo, nem quando da 100%.
        assert pior["intervalo"]["inferior"] < 1.0


def test_reprovacao_separa_uma_peca_de_documento_inexistente(semana: None) -> None:
    """Falta uma peça pede instrução ao cliente; documento inexistente pede bloqueio."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=52")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]
        todos_ruins = dict.fromkeys(lista, "nao_ok")

        _responder(c, fila[0]["amostra_id"], {lista[0]: "nao_ok", lista[1]: "ok"}, "nao_ok")
        _responder(c, fila[1]["amostra_id"], todos_ruins, "nao_ok")

        linhas = c.get("/semanas/49/reprovacoes").json()
        de_budget = next(r for r in linhas if r["tipo"] == "budget")
        assert de_budget["n_reprovado"] == 2
        assert de_budget["por_um_criterio"] == 1
        assert de_budget["por_todos"] == 1


def test_a_soma_das_formas_de_reprovar_fecha_com_o_total(semana: None) -> None:
    """Uma recusa sem critério respondido não pode sumir entre os dois baldes."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=53")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]

        _responder(c, fila[0]["amostra_id"], {lista[0]: "nao_ok", lista[1]: "ok"}, "nao_ok")
        _responder(c, fila[1]["amostra_id"], dict.fromkeys(lista, "nao_ok"), "nao_ok")
        _responder(c, fila[2]["amostra_id"], {}, "nao_ok")

        linhas = c.get("/semanas/49/reprovacoes").json()
        de_budget = next(r for r in linhas if r["tipo"] == "budget")
        assert de_budget["n_reprovado"] == 3
        assert de_budget["sem_criterio"] == 1
        soma = de_budget["por_um_criterio"] + de_budget["por_todos"] + de_budget["sem_criterio"]
        assert soma == de_budget["n_reprovado"]


def test_um_criterio_unico_que_falha_conta_como_peca_faltando(semana: None) -> None:
    """Com uma marca só não há evidência de documento ausente, só de peça faltando."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=54")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]

        _responder(c, fila[0]["amostra_id"], {lista[0]: "nao_ok"}, "nao_ok")

        linhas = c.get("/semanas/49/reprovacoes").json()
        de_budget = next(r for r in linhas if r["tipo"] == "budget")
        assert de_budget["por_um_criterio"] == 1
        assert de_budget["por_todos"] == 0


def test_o_n_do_criterio_conta_quem_respondeu_ele(semana: None) -> None:
    """O grão é a resposta ao critério, não a revisão do tipo: listas parciais existem."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=55")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]

        _responder(c, fila[0]["amostra_id"], {lista[0]: "ok", lista[1]: "ok"}, "ok")
        _responder(c, fila[1]["amostra_id"], {lista[0]: "nao_ok"}, "nao_ok")

        medidos = {c_["criterio"]: c_ for c_ in c.get("/semanas/49/criterios").json()}
        assert medidos[lista[0]]["n_revisado"] == 2
        # O segundo criterio so foi respondido uma vez, e o n dele reflete isso.
        assert medidos[lista[1]]["n_revisado"] == 1


def test_criterio_sem_falha_ainda_carrega_intervalo(semana: None) -> None:
    """Zero reprovações numa amostra pequena não é certeza de zero."""
    with TestClient(criar_app()) as c:
        c.post("/jobs/semanal?semana=49&semente=56")
        fila = c.get("/semanas/49/fila?responsavel=simone").json()
        lista = c.get("/criterios").json()["budget"]

        _responder(c, fila[0]["amostra_id"], {lista[0]: "ok"}, "ok")

        medidos = c.get("/semanas/49/criterios").json()
        medido = next(m for m in medidos if m["criterio"] == lista[0])
        assert medido["taxa"] == 0.0
        assert medido["intervalo"]["superior"] > 0.0
