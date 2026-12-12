"""Retenção mínima dos dados do WhatsApp (LGPD, art. 6º, III, e art. 15).

- Conversa: apagada 24 h depois de cada mensagem (só serve de contexto para a resposta).
- Quem só pesquisou (sem autorizar avisos): apagado após 30 dias sem falar com o Rastro.
- Quem autorizou avisos: mantido até enviar SAIR ou até 12 meses sem interação.
- Ids de mensagem (sem dado pessoal, só para não responder duas vezes): apagados em 2 dias.
"""

from __future__ import annotations

import threading
import time

from sqlalchemy import Connection, text

from rastro.log import log

INTERVALO = 3600  # segundos entre limpezas na API

REGRAS = {
    "mensagens": "DELETE FROM wa_mensagem WHERE criado_em < now() - interval '24 hours'",
    "sem_autorizacao": (
        "DELETE FROM wa_contato WHERE consentiu_em IS NULL AND ultima_msg_em < now() - interval '30 days'"
    ),
    "inativos": "DELETE FROM wa_contato WHERE ultima_msg_em < now() - interval '12 months'",
    "ids_recebidos": "DELETE FROM wa_recebida WHERE criado_em < now() - interval '2 days'",
}


def limpar(conn: Connection) -> dict[str, int]:
    """Aplica as regras de retenção e devolve quantas linhas cada uma apagou. Quem chama faz o commit."""
    apagados = {nome: conn.execute(text(sql)).rowcount for nome, sql in REGRAS.items()}
    if any(apagados.values()):
        log("whatsapp", "retencao", **apagados)
    return apagados


def iniciar(conexao_factory) -> threading.Thread:
    """Limpa a cada hora numa thread de fundo, para cumprir os prazos mesmo sem mensagens novas."""

    def laco() -> None:
        while True:
            try:
                with conexao_factory() as conn:
                    limpar(conn)
            except Exception as exc:
                log("whatsapp", "retencao:erro", erro=repr(exc)[:300])
            time.sleep(INTERVALO)

    t = threading.Thread(target=laco, name="retencao-whatsapp", daemon=True)
    t.start()
    return t
