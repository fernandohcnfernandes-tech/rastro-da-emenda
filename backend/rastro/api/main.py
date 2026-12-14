"""API do Rastro da Emenda."""

from __future__ import annotations

import json
import re
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from sqlalchemy import Connection, text

from rastro import __version__
from rastro.agente import assistente, consultor
from rastro.api import consultas, dossie
from rastro.config import config
from rastro.db.conexao import engine, transacao
from rastro.log import log, proteger_log_de_acesso
from rastro.whatsapp import agente as agente_whatsapp
from rastro.whatsapp import meta, retencao


@asynccontextmanager
async def _ciclo(_app: FastAPI):
    retencao.iniciar(transacao)  # apaga conversas e contatos do WhatsApp nos prazos da LGPD
    yield


app = FastAPI(
    lifespan=_ciclo,
    title="Rastro da Emenda",
    version=__version__,
    description="Segue cada real da emenda parlamentar até o contrato no município. Aponta indícios, não acusações.",
)
# O navegador só fala com o site (que repassa as chamadas à API pelo servidor); outras origens ficam de fora.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in config().cors_origens.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

proteger_log_de_acesso()  # o log de acesso não pode guardar o hub.verify_token do webhook do WhatsApp

Status = Literal["verde", "amarelo", "laranja", "vermelho", "azul", "cinza"]
Alerta = Literal["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9"]


def conexao():
    with engine().connect() as conn:
        yield conn


Conexao = Annotated[Connection, Depends(conexao)]


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"status": "ok", "versao": __version__}


@app.get("/atualizacao")
def atualizacao(conn: Conexao) -> dict:
    return consultas.ultima_atualizacao(conn)


@app.get("/emendas")
def emendas(
    conn: Conexao,
    uf: str | None = Query(None, min_length=2, max_length=2),
    municipio: str | None = Query(None, description="código IBGE ou parte do nome"),
    parlamentar: str | None = None,
    ano: int | None = None,
    status: Status | None = None,
    busca: str | None = Query(None, description="texto livre: beneficiário, município, parlamentar, objeto, número"),
    alerta: Alerta | None = None,
    esfera: Literal["municipal", "estadual"] | None = Query(None, description="municipal ou estadual (inclui o DF)"),
    ordem: Literal["repassado", "recentes", "antigas", "valor"] = "repassado",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
) -> dict:
    filtros = dict(
        uf=uf,
        municipio=municipio,
        parlamentar=parlamentar,
        ano=ano,
        status=status,
        busca=busca,
        alerta=alerta,
        esfera=esfera,
    )
    resultado = consultas.listar_emendas(conn, pagina, tamanho, ordem, **filtros)
    resultado["resumo_status"] = consultas.resumo_status(conn, **filtros)
    return resultado


@app.get("/emendas/{id_plano_acao}")
def emenda(id_plano_acao: int, conn: Conexao) -> dict:
    ficha = consultas.ficha_emenda(conn, id_plano_acao)
    if not ficha:
        raise HTTPException(404, "Plano de ação não encontrado")
    return ficha


@app.head("/emendas/{id_plano_acao}", status_code=204)
def emenda_existe(id_plano_acao: int, conn: Conexao) -> Response:
    existe = conn.execute(
        text("SELECT 1 FROM plano_acao WHERE id_plano_acao = :id_plano_acao"),
        {"id_plano_acao": id_plano_acao},
    ).first()
    if not existe:
        raise HTTPException(404, "Plano de ação não encontrado")
    return Response(status_code=204)


@app.get("/emendas/{id_plano_acao}/dossie.pdf")
def emenda_dossie(id_plano_acao: int, conn: Conexao) -> Response:
    """Dossiê comum: só banco e PDF, nunca chama a IA.

    O antigo `?analise=true` é ignorado de propósito (links antigos continuam abrindo o dossiê comum): um GET pode
    ser seguido por robôs, e era assim que cada emenda virava uma chamada paga. A análise só sai pelo POST abaixo.
    """
    ficha = consultas.ficha_emenda(conn, id_plano_acao)
    if not ficha:
        raise HTTPException(404, "Plano de ação não encontrado")
    return Response(
        dossie.gerar(ficha),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="dossie-emenda-{id_plano_acao}.pdf"'},
    )


def _dossie_com_analise_ligado() -> bool:
    cfg = config()
    return bool(getattr(cfg, "dossie_com_analise", False) and cfg.anthropic_api_key)


@app.post("/emendas/{id_plano_acao}/dossie-com-analise")
def emenda_dossie_com_analise(id_plano_acao: int, conn: Conexao, request: Request) -> Response:
    """Dossiê com a seção "Análise assistida por IA". Só POST (ação explícita na ficha): robôs não seguem.

    Devolve o PDF com a análise ou um erro explícito; nunca o dossiê comum no lugar.
    """
    cfg = config()
    if not getattr(cfg, "dossie_com_analise", False):
        raise HTTPException(503, "Dossiê com análise da IA desativado nesta instalação.")
    if not cfg.anthropic_api_key:
        raise HTTPException(503, "Dossiê com análise da IA indisponível: IA não configurada.")
    ficha = consultas.ficha_emenda(conn, id_plano_acao)
    if not ficha:
        raise HTTPException(404, "Plano de ação não encontrado")
    _limitar(request)
    try:
        resultado = assistente.responder(conn, id_plano_acao, assistente.PERGUNTA_DOSSIE)
    except LookupError:
        raise HTTPException(404, "Plano de ação não encontrado") from None
    except Exception as exc:
        conn.rollback()
        log("api", "dossie_com_analise:erro", plano=id_plano_acao, erro=type(exc).__name__)
        raise HTTPException(
            502, "A IA não conseguiu gerar a análise agora. Tente de novo mais tarde ou baixe o dossiê sem análise."
        ) from None
    texto = (resultado.get("resposta") or "").strip()
    if resultado.get("recusa") or not texto:
        conn.rollback()
        raise HTTPException(502, "A IA não gerou a análise desta emenda. Baixe o dossiê sem análise.")
    conn.commit()  # grava o cache da resposta
    return Response(
        dossie.gerar(ficha, analise_ia=texto),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="dossie-emenda-{id_plano_acao}-com-analise.pdf"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/resumo")
def resumo(conn: Conexao) -> dict:
    return consultas.resumo(conn)


@app.get("/alertas")
def alertas(conn: Conexao) -> list:
    return consultas.alertas(conn)


@app.get("/municipios")
def municipios(
    conn: Conexao,
    busca: str | None = None,
    uf: str | None = Query(None, min_length=2, max_length=2),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(30, ge=1, le=100),
) -> dict:
    return consultas.listar_municipios(conn, busca, uf, pagina, tamanho)


@app.get("/parlamentares")
def parlamentares(
    conn: Conexao,
    busca: str | None = None,
    uf: str | None = Query(None, min_length=2, max_length=2, description="UF do parlamentar"),
    casa: Literal["camara", "senado"] | None = None,
    partido: str | None = Query(None, max_length=20),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(30, ge=1, le=100),
) -> dict:
    resultado = consultas.listar_parlamentares(conn, busca, pagina, tamanho, uf, casa, partido)
    resultado["partidos"] = consultas.partidos(conn)
    return resultado


@app.get("/municipios/{codigo_ibge}")
def municipio(codigo_ibge: str, conn: Conexao) -> dict:
    if not re.fullmatch(r"\d{7}", codigo_ibge):
        raise HTTPException(422, "Código IBGE deve ter 7 dígitos")
    info = consultas.municipio(conn, codigo_ibge)
    if not info:
        raise HTTPException(404, "Município não encontrado")
    return info


@app.get("/parlamentares/{nome}")
def parlamentar(nome: str, conn: Conexao) -> dict:
    if len(nome.strip()) < 3:
        raise HTTPException(422, "Informe ao menos 3 letras do nome")
    info = consultas.parlamentar(conn, nome.strip())
    if not info:
        raise HTTPException(404, "Parlamentar não encontrado")
    return info


@app.get("/mapa")
def mapa(conn: Conexao, uf: str | None = Query(None, min_length=2, max_length=2)) -> list:
    return consultas.mapa(conn, uf)


@app.get("/mapa/estados")
def mapa_estados(conn: Conexao) -> list:
    return consultas.mapa_estados(conn)


@app.get("/cobertura")
def cobertura(conn: Conexao) -> list:
    return consultas.cobertura(conn)


class NovaAssinatura(BaseModel):
    email: str
    tipo: Literal["municipio", "parlamentar"]
    chave: str

    @field_validator("email")
    @classmethod
    def email_valido(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v) or len(v) > 254:
            raise ValueError("e-mail inválido")
        return v

    @field_validator("chave")
    @classmethod
    def chave_valida(cls, v: str) -> str:
        v = v.strip()
        if not v or len(v) > 200:
            raise ValueError("chave inválida")
        return v


@app.post("/assinaturas", status_code=201)
def assinar(nova: NovaAssinatura, conn: Conexao) -> dict:
    if nova.tipo == "municipio" and not re.fullmatch(r"\d{7}", nova.chave):
        raise HTTPException(422, "Para município, a chave é o código IBGE (7 dígitos)")
    conn.execute(
        text("INSERT INTO assinatura (email, tipo, chave) VALUES (:e, :t, :c) ON CONFLICT DO NOTHING"),
        {"e": nova.email, "t": nova.tipo, "c": nova.chave},
    )
    conn.commit()
    return {"ok": True, "mensagem": "Assinatura registrada. Você receberá e-mail quando o status mudar."}


# ----------------------------------------------------------------------------------- contador de acessos

LIMITE_ACESSOS_POR_IP = 30  # visitas contadas por IP a cada hora; o excesso é ignorado sem erro
_acessos: dict[str, deque] = defaultdict(deque)
_trava_acessos = threading.Lock()
_HOJE = "(now() AT TIME ZONE 'America/Sao_Paulo')::date"


def _ip(request: Request) -> str:
    encaminhado = request.headers.get("x-forwarded-for")
    return (encaminhado or (request.client.host if request.client else "?")).split(",")[0].strip()


def _pode_contar(ip: str) -> bool:
    agora = time.monotonic()
    with _trava_acessos:
        fila = _acessos[ip]
        while fila and agora - fila[0] > 3600:
            fila.popleft()
        if len(fila) >= LIMITE_ACESSOS_POR_IP:
            return False
        fila.append(agora)
        if len(_acessos) > 10_000:  # evita crescer sem limite
            for chave in [k for k, v in _acessos.items() if not v]:
                del _acessos[chave]
        return True


def _totais_acessos(conn: Connection) -> dict:
    linha = conn.execute(
        text(
            f"SELECT coalesce(sum(visitas), 0) AS total, min(dia) AS desde, "
            f"coalesce(sum(visitas) FILTER (WHERE dia = {_HOJE}), 0) AS hoje FROM acesso_diario"
        )
    ).one()
    desde = linha.desde.isoformat() if linha.desde else None
    return {"total": int(linha.total), "hoje": int(linha.hoje), "desde": desde}


@app.get("/acessos")
def acessos(conn: Conexao) -> dict:
    return _totais_acessos(conn)


@app.post("/acessos")
def registrar_acesso(request: Request, conn: Conexao) -> dict:
    """Conta uma visita (o site chama uma vez por sessão do navegador). Não guarda IP nem dado pessoal."""
    if _pode_contar(_ip(request)):
        conn.execute(
            text(
                f"INSERT INTO acesso_diario (dia, visitas) VALUES ({_HOJE}, 1) "
                "ON CONFLICT (dia) DO UPDATE SET visitas = acesso_diario.visitas + 1"
            )
        )
        conn.commit()
    return _totais_acessos(conn)


# ----------------------------------------------------------------------------------- assistente de IA

LIMITE_POR_IP = 15  # perguntas por IP a cada 10 minutos
LIMITE_GLOBAL = 60  # perguntas por hora no total, por worker da API (controle de custo)
_uso: dict[str, deque] = defaultdict(deque)
_trava_uso = threading.Lock()


def _limitar(request: Request) -> None:
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0]
    agora = time.monotonic()
    with _trava_uso:
        fila_ip, fila_global = _uso[ip], _uso["*"]
        while fila_ip and agora - fila_ip[0] > 600:
            fila_ip.popleft()
        while fila_global and agora - fila_global[0] > 3600:
            fila_global.popleft()
        if len(fila_ip) >= LIMITE_POR_IP or len(fila_global) >= LIMITE_GLOBAL:
            raise HTTPException(429, "Muitas perguntas em pouco tempo. Tente de novo em alguns minutos.")
        fila_ip.append(agora)
        fila_global.append(agora)


class Mensagem(BaseModel):
    papel: Literal["usuario", "assistente"]
    texto: str


class Pergunta(BaseModel):
    pergunta: str
    historico: list[Mensagem] = []

    @field_validator("pergunta")
    @classmethod
    def pergunta_valida(cls, v: str) -> str:
        v = v.strip()
        if not 3 <= len(v) <= 2000:
            raise ValueError("a pergunta deve ter entre 3 e 2.000 caracteres")
        return v


@app.get("/assistente")
def assistente_status() -> dict:
    return {
        "disponivel": bool(config().anthropic_api_key),
        "modelo": config().modelo_analise,
        "dossie_com_analise": _dossie_com_analise_ligado(),
    }


@app.post("/emendas/{id_plano_acao}/assistente")
def perguntar(id_plano_acao: int, corpo: Pergunta, request: Request, conn: Conexao) -> dict:
    if not config().anthropic_api_key:
        raise HTTPException(503, "Assistente indisponível: IA não configurada")
    _limitar(request)
    try:
        resultado = assistente.responder(
            conn, id_plano_acao, corpo.pergunta, [m.model_dump() for m in corpo.historico[-8:]]
        )
    except LookupError:
        raise HTTPException(404, "Plano de ação não encontrado") from None
    conn.commit()
    return resultado


@app.post("/assistente/perguntar")
def perguntar_portal(corpo: Pergunta, request: Request, conn: Conexao) -> dict:
    """Consultor de IA sobre os dados do portal como um todo."""
    if not config().anthropic_api_key:
        raise HTTPException(503, "Assistente indisponível: IA não configurada")
    _limitar(request)
    resultado = consultor.responder(conn, corpo.pergunta, [m.model_dump() for m in corpo.historico[-8:]])
    conn.commit()
    return resultado


@app.get("/coleta")
def coleta(conn: Conexao) -> list:
    return consultas.coleta(conn)


# ------------------------------------------------------------------------------------- WhatsApp (Cloud API)


@app.get("/whatsapp/webhook")
def whatsapp_verificar(
    modo: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    desafio: str = Query("", alias="hub.challenge"),
) -> Response:
    """Verificação do webhook pela Meta: devolve o hub.challenge se o token combinar."""
    esperado = config().whatsapp_verify_token
    if modo == "subscribe" and esperado and token == esperado:
        return Response(desafio, media_type="text/plain")
    raise HTTPException(403, "token de verificação inválido")


@app.post("/whatsapp/webhook")
async def whatsapp_receber(request: Request, tarefas: BackgroundTasks) -> dict:
    """Recebe mensagens. Responde 200 na hora (a Meta reenvia se demorar) e trata a conversa em segundo plano."""
    corpo = await request.body()
    if not meta.assinatura_valida(corpo, request.headers.get("x-hub-signature-256"), config().whatsapp_app_secret):
        raise HTTPException(401, "assinatura inválida")
    try:
        payload = json.loads(corpo)
    except ValueError:
        raise HTTPException(400, "JSON inválido") from None
    recebidas = meta.mensagens_recebidas(payload)
    if recebidas:
        tarefas.add_task(agente_whatsapp.tratar_webhook, recebidas, transacao, meta.enviar, meta.digitando)
    return {"ok": True}
