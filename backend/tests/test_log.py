import json
import logging

from rastro.log import FiltroAcessoSemSegredos, cronometro, log, ocultar_segredos_da_url


def test_log_emite_json_com_campos(capsys) -> None:
    log("teste", "etapa_x", quantidade=3)
    evento = json.loads(capsys.readouterr().err)
    assert evento["fonte"] == "teste" and evento["etapa"] == "etapa_x" and evento["quantidade"] == 3


def test_cronometro_registra_duracao(capsys) -> None:
    with cronometro("teste", "etapa_y") as info:
        info["quantidade"] = 7
    evento = json.loads(capsys.readouterr().err)
    assert evento["quantidade"] == 7 and "duracao_ms" in evento


def test_ocultar_segredos_da_url() -> None:
    webhook = "/whatsapp/webhook"
    assert ocultar_segredos_da_url(webhook + "?hub.verify_token=segredo&hub.challenge=1") == webhook + "?[removido]"
    assert ocultar_segredos_da_url("/api" + webhook + "?hub.verify_token=segredo") == "/api" + webhook + "?[removido]"
    assert ocultar_segredos_da_url(webhook) == webhook
    assert ocultar_segredos_da_url("/x?hub.verify_token=segredo&a=1") == "/x?hub.verify_token=[removido]&a=1"
    assert ocultar_segredos_da_url("/emendas?uf=RJ") == "/emendas?uf=RJ"


def test_filtro_do_log_de_acesso_remove_o_token() -> None:
    caminho = "/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=segredo&hub.challenge=9"
    rec = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        "",
        0,
        '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "GET", caminho, "1.1", 200),
        None,
    )
    assert FiltroAcessoSemSegredos().filter(rec)
    texto = rec.getMessage()
    assert "segredo" not in texto and "/whatsapp/webhook?[removido]" in texto and "200" in texto
