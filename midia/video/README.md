# Manuais em vídeo (aba Manuais)

Treze vídeos curtos, um por assunto, separados em **Comece por aqui**, **Cadastros** e
**Funcionalidades**. São servidos pelo próprio sistema em `/videos/manuais/` (arquivos em
`frontend/public/videos/manuais/`): `<id>.mp4`, a capa `<id>.jpg` e o índice `manuais.json`, que a
tela lê.

Cada vídeo tem telas reais do sistema (dados de exemplo do seed), narração em voz neural em
português (Microsoft Edge TTS, voz `pt-BR-FranciscaNeural`), legendas, destaque no elemento citado
na hora da fala e trilha de fundo composta por `make_music.py` (sem direitos de terceiros).
O texto da narração é enviado ao serviço de voz da Microsoft (só o roteiro, sem dados reais).

## Como gerar de novo

Use uma pilha separada com banco limpo, para não pegar dados de testes E2E nem mexer no banco do
dia a dia. A chave da IA é falsa: só faz os botões de IA aparecerem nas telas (nada é chamado).

```bash
# 1. Pilha só para os vídeos (portas 2xxxx)
export COMPOSE_PROJECT_NAME=licitaone-video POSTGRES_PORT=25432 RABBITMQ_PORT=25682 \
  RABBITMQ_UI_PORT=25683 S3_PORT=28333 MAILPIT_SMTP_PORT=21025 MAILPIT_UI_PORT=28025 \
  BACKEND_PORT=28080 FRONTEND_PORT=24200 PROMETHEUS_PORT=29090 GRAFANA_PORT=23000 \
  ANTHROPIC_API_KEY=sk-ant-video-capture-sem-uso
docker compose -p licitaone-video up -d --build backend frontend

# 2. Ferramentas (navegador, ffmpeg, voz)
docker build -t licitaone-video-tools midia/video

# 3. Dados extras (proposta, alertas, quadro), telas e vídeos
V="-e SHEMA_ADMIN_PASSWORD=... -v $PWD/midia/video:/video licitaone-video-tools"
docker run --rm $V python3 seed_manuais.py
docker run --rm $V python3 capture_manuais.py            # todas as telas (ou só algumas: ... painel tarefas)
docker run --rm $V python3 make_manuais.py               # todos (ou só um: ... propostas)

cp midia/video/out/manuais/* frontend/public/videos/manuais/

# 4. Desligar a pilha dos vídeos (-v apaga o banco dela)
docker compose -p licitaone-video down -v
```

No Git Bash do Windows, prefixe os `docker run` com `MSYS_NO_PATHCONV=1`.

## Onde mexer

- **Roteiro** de cada manual (texto falado, telas e destaques): lista `MANUAIS` em `make_manuais.py`.
  A ordem da lista é a ordem na tela; a seção de cada um define o grupo.
- **Telas** e os elementos que podem ser destacados: `SHOTS` em `capture_manuais.py`. O destaque só
  acontece se o trecho da fala existir exatamente na narração e o alvo existir em `boxes.json`;
  senão o `make_manuais.py` avisa (`aviso: destaque ... não encaixou`).
- **Pronúncia** (a legenda mantém a grafia): `SPOKEN` em `make_video.py`.
- **Cartela, legendas, destaque e trilha**: `make_video.py` (adaptado do pipeline do TramitAI).

Mudou uma tela do sistema? Recapture só ela e refaça os manuais que a usam.
