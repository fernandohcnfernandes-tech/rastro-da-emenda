"""Logs estruturados em JSON (uma linha por evento) no stderr."""

from __future__ import annotations

import json
import logging
import re
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any


def log(fonte: str, etapa: str, **campos: Any) -> None:
    evento = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), "fonte": fonte, "etapa": etapa, **campos}
    print(json.dumps(evento, ensure_ascii=False, default=str), file=sys.stderr, flush=True)


@contextmanager
def cronometro(fonte: str, etapa: str, **campos: Any) -> Iterator[dict[str, Any]]:
    """Registra `duracao_ms` ao final; o chamador pode preencher `quantidade` no dict devolvido."""
    info: dict[str, Any] = dict(campos)
    inicio = time.monotonic()
    try:
        yield info
    finally:
        log(fonte, etapa, duracao_ms=int((time.monotonic() - inicio) * 1000), **info)


_ROTA_WEBHOOK = re.compile(r"^(/api)?/whatsapp/webhook\b")
_SEGREDO_NA_URL = re.compile(r"(hub\.verify_token|hub\.challenge)=[^&\s]*")


def ocultar_segredos_da_url(caminho: str) -> str:
    """Tira a query do webhook do WhatsApp (traz hub.verify_token) e mascara esses parâmetros em qualquer rota."""
    if _ROTA_WEBHOOK.match(caminho):
        return caminho.split("?", 1)[0] + ("?[removido]" if "?" in caminho else "")
    return _SEGREDO_NA_URL.sub(r"\1=[removido]", caminho)


class FiltroAcessoSemSegredos(logging.Filter):
    """Filtro do log de acesso do uvicorn: o verify_token do WhatsApp não pode ir parar em texto puro nos logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str):
            record.args = (*args[:2], ocultar_segredos_da_url(args[2]), *args[3:])
        return True


def proteger_log_de_acesso() -> None:
    """Instala o filtro uma única vez no logger de acesso do uvicorn."""
    acesso = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, FiltroAcessoSemSegredos) for f in acesso.filters):
        acesso.addFilter(FiltroAcessoSemSegredos())
