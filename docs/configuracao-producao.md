# Configuração segura de produção

O projeto funciona sem serviços pagos para a consulta dos dados já coletados. Banco, IA, e-mail e WhatsApp são configurados por variáveis de ambiente; nenhum segredo deve entrar no Git, em imagens Docker ou em argumentos de linha de comando.

## Onde guardar os valores

- Desenvolvimento: copie `.env.example` para `.env`; o arquivo é ignorado pelo Git.
- Servidor: use um cofre de segredos ou um `.env` com proprietário exclusivo do serviço e permissão `600`.
- GitHub Actions: use *Actions secrets*. O workflow semanal não executa a carga quando `DATABASE_URL` não está configurada.
- Nunca cole valores em issue, log, screenshot, `docker-compose.prod.yml` ou documentação.

O `docker-compose.prod.yml` define `AMBIENTE=producao`. Nesse modo, o Pydantic interrompe a inicialização antes de acessar serviços externos quando encontra configuração insegura ou incompleta. A mensagem cita apenas os nomes das variáveis, nunca seus valores.

## Variáveis por recurso

| Recurso | Obrigatórias | Comportamento sem configuração |
|---|---|---|
| Banco | `POSTGRES_PASSWORD`; o compose monta `DATABASE_URL` internamente | produção não inicia |
| Site e CORS | `URL_SITE` em HTTPS e a mesma origem em `CORS_ORIGENS` | produção não inicia |
| Classificação em massa por IA | `ANTHROPIC_API_KEY` quando `MOTOR_USA_IA=true` | usa heurística quando a IA está desligada |
| Dossiê com análise | `ANTHROPIC_API_KEY` quando `DOSSIE_COM_ANALISE=true` | botão fica indisponível |
| Portal da Transparência | `PORTAL_TRANSPARENCIA_API_KEY` | usa o arquivo oficial aberto da CGU |
| E-mail | `SMTP_HOST` e `EMAIL_REMETENTE`; `SMTP_USER` e `SMTP_PASSWORD` somente se o relay exigir autenticação | mensagens são registradas, mas não enviadas |
| WhatsApp | `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN` | webhook recusa assinaturas e não envia mensagens |

No SMTP, host e remetente formam o par mínimo; usuário e senha também devem ser informados juntos quando houver autenticação. O grupo WhatsApp é validado como “todos ou nenhum”. Preencher apenas parte de um grupo impede a inicialização em produção.

Como o compose monta a URL de conexão a partir de `POSTGRES_PASSWORD`, use uma senha longa composta por letras, números e `._~-`. Caracteres reservados de URL, como `@`, `:`, `/`, `#`, `?` e `$`, exigem codificação percentual e não devem ser usados diretamente nessa variável.

## Rotação e exposição acidental

1. Revogue ou rotacione imediatamente o valor no provedor.
2. Atualize o cofre ou `.env` sem registrar o valor no terminal compartilhado.
3. Recrie somente os contêineres que consomem a variável.
4. Confirme saúde, logs sem valores e funcionamento do recurso.
5. Se o valor entrou no Git, trate-o como comprometido mesmo após removê-lo do arquivo; revogue-o antes de limpar o histórico.

## Verificação antes do deploy

```bash
chmod 600 .env
docker compose -f docker-compose.prod.yml --env-file .env config --quiet
docker compose -f docker-compose.prod.yml --env-file .env run --rm --no-deps api \
  python -c "from rastro.config import config; config()"
cd backend && pytest -q tests/test_config.py
```

A segunda etapa valida o conteúdo real do `.env` dentro da mesma imagem e do mesmo serviço usados no deploy, sem conectar ao banco ou a APIs externas. A aplicação repete essa validação automaticamente ao iniciar com `AMBIENTE=producao`.
