"""Agente do WhatsApp: assinatura e payload da Meta, comandos, avisos e o fluxo completo no banco de teste."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from rastro import config as modulo_config
from rastro.alertas import Mudanca
from rastro.db import conexao
from rastro.whatsapp import agente, meta, retencao
from rastro.whatsapp.avisos import Assinante, montar_avisos
from tests.test_api import _popular, _url_teste

SEGREDO = "segredo-de-teste"


def _payload(texto: str, id_msg: str = "wamid.1", telefone: str = "5584999990000") -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messages": [{"id": id_msg, "from": telefone, "type": "text", "text": {"body": texto}}]
                        },
                    }
                ]
            }
        ],
    }


def _assinar(corpo: bytes) -> str:
    return "sha256=" + hmac.new(SEGREDO.encode(), corpo, hashlib.sha256).hexdigest()


# --------------------------------------------------------------------------------------------- sem banco


def test_assinatura() -> None:
    corpo = b'{"a": 1}'
    assert meta.assinatura_valida(corpo, _assinar(corpo), SEGREDO)
    assert not meta.assinatura_valida(corpo + b" ", _assinar(corpo), SEGREDO)
    assert not meta.assinatura_valida(corpo, None, SEGREDO)
    assert not meta.assinatura_valida(corpo, _assinar(corpo), "")  # sem segredo configurado: recusa


def test_mensagens_recebidas_ignora_status_e_le_botao() -> None:
    p = _payload("  Oi ")
    p["entry"][0]["changes"].append({"value": {"statuses": [{"id": "x", "status": "delivered"}]}})
    p["entry"][0]["changes"][0]["value"]["messages"].append(
        {
            "id": "wamid.2",
            "from": "55",
            "type": "interactive",
            "interactive": {"button_reply": {"id": "consentir", "title": "Sim"}},
        }
    )
    p["entry"][0]["changes"][0]["value"]["messages"].append({"id": "wamid.3", "from": "55", "type": "audio"})
    assert meta.mensagens_recebidas(p) == [
        meta.Recebida("wamid.1", "5584999990000", "Oi"),
        meta.Recebida("wamid.2", "55", "Sim", "consentir"),
        meta.Recebida("wamid.3", "55", ""),
    ]


def test_saudacao_reconhece_cumprimento_e_mensagem_do_site() -> None:
    for texto in ("Oi", "olá!", "Oi, tudo bem?", "Bom dia!!", "Olá! Quero usar o Rastro da Emenda no WhatsApp."):
        assert agente._saudacao(agente.normalizar(texto)), texto
    for texto in ("Oi, quantas emendas o senador X mandou para Natal?", "Natal/RN", "menu"):
        assert not agente._saudacao(agente.normalizar(texto)), texto


def test_normalizar_comandos() -> None:
    assert agente.normalizar("  não! ") == "NAO"
    assert agente.normalizar("Meus   dados") == "MEUS DADOS"
    assert agente.normalizar("Frequência") == "FREQUENCIA"


def test_montar_avisos_limita_itens_e_respeita_frequencia() -> None:
    agora = datetime(2026, 12, 12, tzinfo=UTC)
    mudancas = [
        Mudanca(i, f"2024{i}", "MUN", "2401859", "Fulana", "azul", "verde" if i else "amarelo") for i in range(7)
    ]
    assinantes = [
        Assinante("1", "semanal", "2401859", "Exemplo/RN", agora - timedelta(hours=2)),
        Assinante("2", "importante", "2401859", "Exemplo/RN", agora - timedelta(days=3)),
        Assinante("3", "semanal", "9999999", "Outra/RN", agora),
    ]
    avisos = montar_avisos(mudancas, assinantes, "https://site/", agora)
    assert [(a.telefone, a.quantidade, a.na_janela) for a in avisos] == [("1", 7, True), ("2", 6, False)]
    assert avisos[0].texto.count("• Emenda") == 5 and "e mais 2" in avisos[0].texto
    assert "https://site/emendas/1" in avisos[0].texto and avisos[0].link == "https://site/municipios/2401859"


# --------------------------------------------------------------------------------------------- com banco


@pytest.fixture(scope="module")
def banco():
    mp = pytest.MonkeyPatch()
    admin, teste = _url_teste()
    try:
        eng = create_engine(admin, isolation_level="AUTOCOMMIT")
        with eng.connect() as c:
            c.execute(text("DROP DATABASE IF EXISTS rastro_teste WITH (FORCE)"))
            c.execute(text("CREATE DATABASE rastro_teste"))
        eng.dispose()
    except Exception as exc:  # pragma: no cover - ambiente sem banco
        pytest.skip(f"PostgreSQL indisponível: {exc}")
    mp.setenv("DATABASE_URL", teste)
    mp.setenv("WHATSAPP_APP_SECRET", SEGREDO)
    mp.setenv("WHATSAPP_VERIFY_TOKEN", "token-verificacao")
    mp.setenv("URL_SITE", "https://rastro.teste")
    modulo_config.config.cache_clear()
    conexao.engine.cache_clear()
    from rastro.db.migrar import aplicar

    aplicar()
    _popular()
    yield
    conexao.engine().dispose()
    conexao.engine.cache_clear()
    mp.undo()
    modulo_config.config.cache_clear()


class _ClienteFalso:
    """Imita o SDK: 1ª chamada pede a ferramenta buscar_municipio, 2ª responde com texto."""

    def __init__(self) -> None:
        self.chamadas: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._criar))

    def _criar(self, **kw):
        self.chamadas.append(kw)
        if len(self.chamadas) == 1:
            uso = SimpleNamespace(type="tool_use", id="t1", name="buscar_municipio", input={"nome": "Exemplo"})
            return SimpleNamespace(stop_reason="tool_use", content=[uso], model="falso")
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="Achei Exemplo do Norte/RN.")],
            model="falso",
        )


def _processar(texto: str, id_msg: str, cliente=None, botao: str = ""):
    with conexao.transacao() as conn:
        return agente.processar(conn, meta.Recebida(id_msg, "5584999990000", texto, botao), cliente)


def _contar(tabela: str) -> int:
    with conexao.transacao() as conn:
        return conn.execute(text(f"SELECT count(*) FROM {tabela} WHERE telefone = '5584999990000'")).scalar_one()


def test_fluxo_consentimento_ferramentas_e_sair(banco) -> None:
    boas_vindas = _processar("Olá!", "m1")
    assert boas_vindas == agente.SAUDACAO and len(boas_vindas.botoes) == 3
    assert all(len(t) <= 20 for _, t in boas_vindas.botoes) and len(boas_vindas.texto) <= 1024
    assert _processar("oi", "m1") is None  # reenvio da Meta: ignorado
    assert _processar("Buscar obra", "m2", botao="pesquisar_obra") == agente.PEDIDOS["pesquisar_obra"]
    assert _contar("wa_contato") == 1 and _contar("wa_mensagem") == 4  # pesquisa sem cadastro de avisos

    cliente = _ClienteFalso()
    assert _processar("Exemplo do Norte", "m4", cliente) == "Achei Exemplo do Norte/RN."
    resultado = cliente.chamadas[1]["messages"][-1]["content"][0]["content"]
    assert "2401859" in resultado  # a ferramenta leu o banco do Rastro
    assert "5584999990000" not in json.dumps(cliente.chamadas[0]["messages"], default=str)  # telefone não vai para a IA

    with conexao.transacao() as conn:  # acompanhar exige autorização
        assert agente.executar_ferramenta(conn, "5584999990000", "acompanhar_cidade", {"codigo_ibge": "2401859"}) == {
            "erro": agente.SEM_CONSENTIMENTO
        }
        conn.execute(text("UPDATE wa_contato SET consentiu_em = now()"))
        assert agente.executar_ferramenta(conn, "5584999990000", "acompanhar_cidade", {"codigo_ibge": "2401859"})["ok"]
        retrato = agente.executar_ferramenta(conn, "5584999990000", "retrato_municipio", {"codigo_ibge": "2401859"})
        assert retrato["total_emendas"] == 2 and retrato["emendas_por_cor"] == {"verde": 1, "vermelho": 1}
        assert retrato["maiores_emendas"][0]["link"].startswith("https://rastro.teste/emendas/")
        assert agente.executar_ferramenta(conn, "5584999990000", "acompanhar_parlamentar", {"nome_parlamentar": "X"})[
            "erro"
        ]
        assert agente.executar_ferramenta(
            conn, "5584999990000", "acompanhar_parlamentar", {"nome_parlamentar": "Fulana de Tal"}
        )["ok"]
        # pesquisa: "quantas emendas a Fulana mandou para Exemplo do Norte?" usa as ferramentas do consultor
        nomes = {f["name"] for f in agente.FERRAMENTAS}
        assert agente.PESQUISA <= nomes and len(nomes) == len(agente.FERRAMENTAS)
        busca = agente.executar_ferramenta(
            conn, "5584999990000", "buscar_emendas", {"parlamentar": "Fulana de Tal", "municipio": "2401859"}
        )
        assert busca["total"] >= 1 and busca["repassado_total"] > 0
        ranking = agente.executar_ferramenta(
            conn, "5584999990000", "ranking", {"agrupar_por": "municipio", "metrica": "emendas", "uf": "RN"}
        )
        assert ranking[0]["grupo"] == "Exemplo do Norte/RN"

    dados = _processar("meus dados", "m5")
    assert "Exemplo do Norte/RN" in dados and "Fulana de Tal" in dados
    assert _contar("wa_mensagem") == 6

    assert _processar("SAIR", "m6") == agente.SAIU
    assert (_contar("wa_contato"), _contar("wa_cidade"), _contar("wa_parlamentar"), _contar("wa_mensagem")) == (0,) * 4


def test_pedido_de_autorizacao_com_botoes(banco) -> None:
    tel = "5511000000000"
    with conexao.transacao() as conn:
        agente.processar(conn, meta.Recebida("r1", tel, "oi"), None)
        agente._guardar(conn, tel, "assistente", agente.PEDE_CONSENTIMENTO.texto)  # como a IA faria ao acompanhar
        assert agente.processar(conn, meta.Recebida("r2", tel, "não"), None) == agente.RECUSOU
        assert not agente._consentiu(conn, tel)
        assert agente.processar(conn, meta.Recebida("r3", tel, "Sim, pode guardar", "consentir"), None)
        assert agente._consentiu(conn, tel)


def test_retencao_apaga_nos_prazos(banco) -> None:
    with conexao.transacao() as conn:
        conn.execute(
            text(
                "INSERT INTO wa_contato (telefone, consentiu_em, ultima_msg_em) VALUES"
                " ('1', NULL, now()),"  # pesquisou hoje: fica
                " ('2', NULL, now() - interval '31 days'),"  # só pesquisou, sumiu há 31 dias: sai
                " ('3', now(), now() - interval '200 days'),"  # autorizou avisos: fica
                " ('4', now(), now() - interval '13 months')"  # autorizou, 13 meses sem conversa: sai
            )
        )
        conn.execute(
            text(
                "INSERT INTO wa_mensagem (telefone, papel, texto, criado_em) VALUES"
                " ('1', 'usuario', 'antiga', now() - interval '25 hours'), ('1', 'usuario', 'nova', now())"
            )
        )
        conn.execute(text("INSERT INTO wa_recebida VALUES ('velho', now() - interval '3 days'), ('novo', now())"))
        assert retencao.limpar(conn) == {"mensagens": 1, "sem_autorizacao": 1, "inativos": 1, "ids_recebidos": 1}
        assert [
            r[0] for r in conn.execute(text("SELECT telefone FROM wa_contato WHERE length(telefone) = 1 ORDER BY 1"))
        ] == ["1", "3"]
        assert conn.execute(text("SELECT texto FROM wa_mensagem WHERE telefone = '1'")).scalars().all() == ["nova"]
        assert retencao.limpar(conn) == dict.fromkeys(retencao.REGRAS, 0)  # idempotente


def test_webhook_verificacao_e_assinatura(banco, monkeypatch) -> None:
    from rastro.api.main import app

    enviados: list[dict] = []
    monkeypatch.setattr(meta, "_postar", lambda corpo: enviados.append(corpo) or True)
    cli = TestClient(app)
    ok = cli.get(
        "/whatsapp/webhook",
        params={"hub.mode": "subscribe", "hub.verify_token": "token-verificacao", "hub.challenge": "123"},
    )
    assert ok.status_code == 200 and ok.text == "123"
    assert cli.get("/whatsapp/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "x"}).status_code == 403

    corpo = json.dumps(_payload("oi", "w1", "5521000000000")).encode()
    assert cli.post("/whatsapp/webhook", content=corpo, headers={"x-hub-signature-256": "sha256=0"}).status_code == 401
    r = cli.post("/whatsapp/webhook", content=corpo, headers={"x-hub-signature-256": _assinar(corpo)})
    assert r.status_code == 200
    assert len(enviados) == 2  # tarefa em segundo plano roda ao fim da resposta
    assert enviados[0] == {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": "w1",
        "typing_indicator": {"type": "text"},
    }
    assert enviados[1]["to"] == "5521000000000" and enviados[1]["type"] == "interactive"
    botoes = enviados[1]["interactive"]["action"]["buttons"]
    assert [b["reply"]["id"] for b in botoes] == ["pesquisar_emenda", "pesquisar_parlamentar", "pesquisar_obra"]
