import pytest
from pydantic import ValidationError

from rastro.config import Config

BASE_PRODUCAO = {
    "ambiente": "producao",
    "database_url": "postgresql+psycopg://rastro:senha@db:5432/rastro",
    "url_site": "https://rastro.exemplo",
    "cors_origens": "https://rastro.exemplo",
    "anthropic_api_key": "",
    "motor_usa_ia": False,
    "dossie_com_analise": False,
    "smtp_host": "",
    "smtp_user": "",
    "smtp_password": "",
    "email_remetente": "",
    "whatsapp_phone_number_id": "",
    "whatsapp_access_token": "",
    "whatsapp_app_secret": "",
    "whatsapp_verify_token": "",
}


def cfg(**alteracoes) -> Config:
    return Config(_env_file=None, **(BASE_PRODUCAO | alteracoes))  # type: ignore[call-arg]


def test_configuracao_minima_de_producao_e_valida() -> None:
    assert cfg().ambiente == "producao"


@pytest.mark.parametrize(
    ("alteracoes", "mensagem"),
    [
        ({"database_url": "postgresql+psycopg://rastro:***@db/rastro"}, "DATABASE_URL"),
        ({"database_url": "postgresql+psycopg://rastro:@db/rastro"}, "senha não vazia"),
        ({"url_site": "http://rastro.exemplo"}, "HTTPS"),
        ({"cors_origens": "*"}, "CORS_ORIGENS"),
        ({"motor_usa_ia": True}, "ANTHROPIC_API_KEY"),
        ({"dossie_com_analise": True}, "ANTHROPIC_API_KEY"),
        ({"whatsapp_phone_number_id": "123"}, "WHATSAPP_ACCESS_TOKEN"),
        ({"smtp_host": "smtp.exemplo"}, "EMAIL_REMETENTE"),
    ],
)
def test_configuracao_incompleta_falha_sem_expor_valores(alteracoes: dict, mensagem: str) -> None:
    with pytest.raises(ValidationError) as erro:
        cfg(**alteracoes)
    texto = str(erro.value)
    assert mensagem in texto
    assert "senha@db" not in texto


def test_erro_nao_expoe_segredo_mesmo_quando_e_o_ultimo_campo() -> None:
    segredo = "token-supersecreto-no-final"
    with pytest.raises(ValidationError) as erro:
        cfg(whatsapp_access_token=segredo)
    assert segredo not in str(erro.value)


def test_smtp_sem_autenticacao_e_aceito() -> None:
    assert cfg(smtp_host="smtp.exemplo", email_remetente="rastro@exemplo").smtp_user == ""


def test_modo_desenvolvimento_permanece_permissivo() -> None:
    assert Config(_env_file=None).ambiente == "desenvolvimento"  # type: ignore[call-arg]


def test_recursos_opcionais_completos_sao_aceitos() -> None:
    configuracao = cfg(
        motor_usa_ia=True,
        anthropic_api_key="chave-teste",
        smtp_host="smtp.exemplo",
        email_remetente="rastro@exemplo",
        smtp_user="usuario",
        smtp_password="senha-smtp",
        whatsapp_phone_number_id="123",
        whatsapp_access_token="token",
        whatsapp_app_secret="segredo",
        whatsapp_verify_token="verificador",
    )
    assert configuracao.motor_usa_ia is True
