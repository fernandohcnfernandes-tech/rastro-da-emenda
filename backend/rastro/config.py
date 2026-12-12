"""Configuração lida do ambiente (.env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "postgresql+psycopg://rastro:rastro@localhost:5432/rastro"

    anthropic_api_key: str = ""
    anthropic_workspace_id: str = ""  # exigido quando a chave não é vinculada a um workspace
    # Classificação em massa pelo motor custa por chamada: só liga com decisão explícita (MOTOR_USA_IA=true).
    motor_usa_ia: bool = False
    modelo_motor: str = ""  # vazio = MODELO_ANALISE para contratos e MODELO_RAPIDO para diários
    modelo_rapido: str = "claude-haiku-5-5"
    modelo_analise: str = "claude-sonnet-5-5"
    # Dossiê com análise da IA (uma chamada ao MODELO_ANALISE por emenda, com cache): só com DOSSIE_COM_ANALISE=true
    # e ANTHROPIC_API_KEY. Desativado em 25/11/2026 porque robôs seguiam o link GET; desde 12/12/2026 a análise só
    # sai por POST (botão na ficha) e o GET do dossiê nunca chama a IA. Ver docs/decisoes.md.
    dossie_com_analise: bool = False

    portal_transparencia_api_key: str = ""

    transferegov_base_url: str = "https://api.transferegov.gestao.gov.br/transferenciasespeciais"
    portal_base_url: str = "https://api.portaldatransparencia.gov.br/api-de-dados"
    pncp_base_url: str = "https://pncp.gov.br/api/consulta"
    querido_diario_base_url: str = "https://api.queridodiario.org.br"
    ibge_base_url: str = "https://servicodados.ibge.gov.br/api"

    data_inicio: str = "2024-01-01"
    prazo_sem_evidencia_dias: int = 180
    limite_populacao_pequeno: int = 20_000
    querido_diario_req_por_minuto: int = 60

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_remetente: str = ""
    url_site: str = "http://localhost:3000"
    # Origens aceitas pelo CORS da API, separadas por vírgula.
    cors_origens: str = "https://rastrodaemenda.com.br,http://localhost:3000"

    # WhatsApp (Cloud API oficial da Meta): agente "Rastro no WhatsApp"
    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""
    whatsapp_app_secret: str = ""  # valida a assinatura X-Hub-Signature-256 do webhook
    whatsapp_verify_token: str = ""  # combinado com o painel da Meta ao cadastrar o webhook
    whatsapp_api_version: str = "v23.0"
    whatsapp_template_atualizacao: str = ""  # template aprovado para avisos fora da janela de 24h
    whatsapp_template_idioma: str = "pt_BR"
    whatsapp_modelo: str = ""  # vazio = MODELO_RAPIDO
    whatsapp_max_cidades: int = 3
    whatsapp_max_parlamentares: int = 5


@lru_cache
def config() -> Config:
    return Config()
