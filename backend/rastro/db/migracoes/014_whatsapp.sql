-- Agente "Rastro no WhatsApp" (12/12/2026).
-- LGPD: guarda só telefone, cidades, parlamentares favoritos e frequência, mais o histórico curto da conversa.
-- SAIR apaga a linha de wa_contato e, em cascata, todo o resto do número.

CREATE TABLE IF NOT EXISTS wa_contato (
    telefone        text PRIMARY KEY,                     -- só dígitos, com DDI (ex.: 5584999990000)
    consentiu_em    timestamptz,                          -- NULL: consentimento pedido e ainda não dado
    frequencia      text NOT NULL DEFAULT 'semanal' CHECK (frequencia IN ('semanal', 'importante')),
    ultima_msg_em   timestamptz NOT NULL DEFAULT now(),   -- janela de 24h da Meta para texto livre
    criado_em       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS wa_cidade (
    telefone        text NOT NULL REFERENCES wa_contato (telefone) ON DELETE CASCADE,
    codigo_ibge     text NOT NULL,
    criado_em       timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (telefone, codigo_ibge)
);

CREATE TABLE IF NOT EXISTS wa_parlamentar (
    telefone        text NOT NULL REFERENCES wa_contato (telefone) ON DELETE CASCADE,
    nome            text NOT NULL,                        -- como aparece em plano_acao.parlamentar_nome
    criado_em       timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (telefone, nome)
);

CREATE TABLE IF NOT EXISTS wa_mensagem (
    id              bigserial PRIMARY KEY,
    telefone        text NOT NULL REFERENCES wa_contato (telefone) ON DELETE CASCADE,
    papel           text NOT NULL CHECK (papel IN ('usuario', 'assistente')),
    texto           text NOT NULL,
    criado_em       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS wa_mensagem_telefone ON wa_mensagem (telefone, id DESC);

-- Ids de mensagem já processados: a Meta reenvia o webhook se não receber 200 a tempo. Sem dado pessoal.
CREATE TABLE IF NOT EXISTS wa_recebida (
    id_mensagem     text PRIMARY KEY,
    criado_em       timestamptz NOT NULL DEFAULT now()
);
