"""Cliente mínimo da WhatsApp Cloud API: assinatura do webhook, leitura do payload e envio de mensagens."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Any

import httpx

from rastro.config import config
from rastro.log import log

LIMITE_TEXTO = 4096  # tamanho máximo de uma mensagem de texto na Cloud API


@dataclass(frozen=True)
class Recebida:
    id_mensagem: str
    telefone: str
    texto: str
    botao: str = ""  # id do botão tocado (resposta interativa), vazio para texto digitado


@dataclass(frozen=True)
class Resposta:
    """Mensagem com botões de resposta rápida: até 3, título com até 20 caracteres."""

    texto: str
    botoes: tuple[tuple[str, str], ...]  # (id, título)
    rodape: str = ""


def assinatura_valida(corpo: bytes, cabecalho: str | None, segredo: str) -> bool:
    """Confere X-Hub-Signature-256 (HMAC-SHA256 do corpo bruto com a chave secreta do app). Sem segredo, recusa."""
    if not segredo or not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho.removeprefix("sha256="))


def mensagens_recebidas(payload: dict[str, Any]) -> list[Recebida]:
    """Extrai as mensagens de texto (e respostas de botão) do payload do webhook. Status de entrega são ignorados."""
    saida: list[Recebida] = []
    for entrada in payload.get("entry") or []:
        for mudanca in entrada.get("changes") or []:
            valor = mudanca.get("value") or {}
            for m in valor.get("messages") or []:
                tipo, botao = m.get("type"), ""
                if tipo == "text":
                    texto = (m.get("text") or {}).get("body", "")
                elif tipo == "button":
                    b = m.get("button") or {}
                    texto, botao = b.get("text", ""), b.get("payload", "")
                elif tipo == "interactive":
                    i = m.get("interactive") or {}
                    r = i.get("button_reply") or i.get("list_reply") or {}
                    texto, botao = r.get("title", ""), r.get("id", "")
                else:
                    texto = ""  # áudio, imagem etc.: o agente responde que só entende texto
                if m.get("id") and m.get("from"):
                    saida.append(Recebida(m["id"], m["from"], texto.strip(), botao or ""))
    return saida


def final_telefone(telefone: str) -> str:
    """Só os 4 últimos dígitos, para log."""
    return "***" + telefone[-4:]


def _url() -> str:
    cfg = config()
    return f"https://graph.facebook.com/{cfg.whatsapp_api_version}/{cfg.whatsapp_phone_number_id}/messages"


def _postar(corpo: dict[str, Any]) -> bool:
    cfg = config()
    if not (cfg.whatsapp_access_token and cfg.whatsapp_phone_number_id):
        log("whatsapp", "sem_credenciais", destinatario=final_telefone(corpo.get("to", "")))
        return False
    resp = httpx.post(_url(), json=corpo, headers={"Authorization": f"Bearer {cfg.whatsapp_access_token}"}, timeout=20)
    if resp.status_code >= 400:
        log("whatsapp", "envio:erro", status=resp.status_code, erro=resp.text[:300])
        return False
    return True


def enviar_texto(telefone: str, texto: str) -> bool:
    """Texto livre: só é entregue dentro da janela de 24h desde a última mensagem do cidadão."""
    return _postar(
        {
            "messaging_product": "whatsapp",
            "to": telefone,
            "type": "text",
            "text": {"body": texto[:LIMITE_TEXTO], "preview_url": False},
        }
    )


def enviar_botoes(telefone: str, resposta: Resposta) -> bool:
    """Mensagem interativa com botões (corpo até 1024 caracteres). Só dentro da janela de 24h."""
    interativo: dict[str, Any] = {
        "type": "button",
        "body": {"text": resposta.texto[:1024]},
        "action": {"buttons": [{"type": "reply", "reply": {"id": i, "title": t[:20]}} for i, t in resposta.botoes[:3]]},
    }
    if resposta.rodape:
        interativo["footer"] = {"text": resposta.rodape[:60]}
    return _postar({"messaging_product": "whatsapp", "to": telefone, "type": "interactive", "interactive": interativo})


def digitando(id_mensagem: str) -> bool:
    """Marca a mensagem como lida e mostra "digitando..." ao cidadão (some com a resposta ou após 25 s)."""
    return _postar(
        {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": id_mensagem,
            "typing_indicator": {"type": "text"},
        }
    )


def enviar(telefone: str, resposta: str | Resposta) -> bool:
    """Envia texto ou mensagem com botões, conforme o tipo da resposta do agente."""
    if isinstance(resposta, Resposta):
        return enviar_botoes(telefone, resposta)
    return enviar_texto(telefone, resposta)


def enviar_template(telefone: str, nome: str, parametros: list[str]) -> bool:
    """Template aprovado pela Meta (necessário fora da janela de 24h). Parâmetros não podem ter quebra de linha."""
    return _postar(
        {
            "messaging_product": "whatsapp",
            "to": telefone,
            "type": "template",
            "template": {
                "name": nome,
                "language": {"code": config().whatsapp_template_idioma},
                "components": [
                    {
                        "type": "body",
                        "parameters": [{"type": "text", "text": " ".join(p.split())[:1000]} for p in parametros],
                    }
                ],
            },
        }
    )
