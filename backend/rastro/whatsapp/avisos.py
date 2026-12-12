"""Avisos semanais por WhatsApp: mudanças de cor nas emendas das cidades que cada número acompanha.

Roda dentro da atualização semanal, logo depois dos alertas por e-mail (no máximo 1 mensagem por cidade por semana).
Fora da janela de 24h a Meta só entrega template aprovado (WHATSAPP_TEMPLATE_ATUALIZACAO); sem template, o aviso
só sai para quem conversou nas últimas 24h.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from rastro.alertas import Mudanca
from rastro.config import config
from rastro.db.conexao import transacao
from rastro.log import log
from rastro.whatsapp import meta

MAX_ITENS = 5
IMPORTANTES = {"vermelho", "verde"}  # frequência "importante": só mudanças para essas cores


@dataclass(frozen=True)
class Assinante:
    telefone: str
    frequencia: str
    codigo_ibge: str
    cidade: str  # "Município/UF"
    ultima_msg_em: datetime


@dataclass(frozen=True)
class Aviso:
    telefone: str
    cidade: str
    quantidade: int
    texto: str
    link: str
    na_janela: bool


def montar_avisos(mudancas: list[Mudanca], assinantes: list[Assinante], url_site: str, agora: datetime) -> list[Aviso]:
    """Função pura: um aviso por (número, cidade) com novidade."""
    url = url_site.rstrip("/")
    avisos = []
    for a in assinantes:
        lista = [m for m in mudancas if m.codigo_ibge == a.codigo_ibge]
        if a.frequencia == "importante":
            lista = [m for m in lista if m.depois in IMPORTANTES]
        if not lista:
            continue
        linhas = [f"📍 {a.cidade}: novidade nas emendas"]
        for m in lista[:MAX_ITENS]:
            de = m.antes or "sem avaliação"
            linhas.append(
                f"• Emenda {m.emenda_numero or m.id_plano_acao} de {m.parlamentar or 'autor não informado'}: "
                f"{de} → {m.depois}. Ver detalhes: {url}/emendas/{m.id_plano_acao}"
            )
        link = f"{url}/municipios/{a.codigo_ibge}"
        if len(lista) > MAX_ITENS:
            linhas.append(f"• e mais {len(lista) - MAX_ITENS}. Todas em {link}")
        linhas += ["", "As cores são indícios para orientar a fiscalização, nunca acusação. Para sair, envie SAIR."]
        avisos.append(
            Aviso(
                a.telefone, a.cidade, len(lista), "\n".join(linhas), link, agora - a.ultima_msg_em < timedelta(hours=24)
            )
        )
    return avisos


def _assinantes() -> list[Assinante]:
    with transacao() as conn:
        linhas = conn.execute(
            text(
                "SELECT c.telefone, c.frequencia, w.codigo_ibge, coalesce(m.nome || '/' || m.uf, w.codigo_ibge),"
                " c.ultima_msg_em FROM wa_contato c JOIN wa_cidade w USING (telefone)"
                " LEFT JOIN municipio m ON m.codigo_ibge = w.codigo_ibge WHERE c.consentiu_em IS NOT NULL"
            )
        ).all()
    return [Assinante(*r) for r in linhas]


def enviar(
    mudancas: list[Mudanca],
    enviar_texto: Callable = meta.enviar_texto,
    enviar_template: Callable = meta.enviar_template,
) -> dict[str, int]:
    cfg = config()
    avisos = montar_avisos(mudancas, _assinantes(), cfg.url_site, datetime.now(UTC))
    enviados = fora_da_janela = 0
    for a in avisos:
        if cfg.whatsapp_template_atualizacao:
            ok = enviar_template(a.telefone, cfg.whatsapp_template_atualizacao, [a.cidade, str(a.quantidade), a.link])
        elif a.na_janela:
            ok = enviar_texto(a.telefone, a.texto)
        else:
            fora_da_janela += 1
            continue
        enviados += int(ok)
    log("whatsapp", "avisos", quantidade=len(avisos), enviados=enviados, fora_da_janela=fora_da_janela)
    return {"avisos": len(avisos), "enviados": enviados, "fora_da_janela": fora_da_janela}
