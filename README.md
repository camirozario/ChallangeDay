# Pulse

Base do Talent Flow da Zappts para registrar solicitações, reaproveitar conhecimento e encaminhar casos sem resposta confiável para atendimento humano.

## O que já funciona

- Dashboard operacional com indicadores.
- Cadastro de solicitações com validação e anexos.
- Fluxo demonstrativo de orientação encontrada.
- Encaminhamento para atendimento humano.
- Histórico e acompanhamento de status.
- Estados de carregamento, vazio, erro e sucesso.
- Layout responsivo e navegação por teclado.
- Persistência no navegador quando o Flask não está disponível.
- API REST Flask com SQLAlchemy, SQLite e upload local.

## Executar com o backend local

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

Abra `http://127.0.0.1:5000`. O Flask serve o frontend e cria automaticamente o banco `backend/instance/pulse.db`.

## Executar somente o frontend

Use qualquer servidor estático na raiz do projeto ou acesse o deploy da Vercel. Sem a API, o Pulse utiliza `localStorage` para manter a demonstração funcional.

## Integração futura da LLM

O contrato está isolado em `backend/app/services/guidance.py`. Substitua a implementação demonstrativa sem alterar rotas, modelos ou componentes do frontend.

## Persistência em produção

SQLite e a pasta local de uploads são adequados para desenvolvimento. Em produção, configure `DATABASE_URL` para PostgreSQL e substitua o armazenamento de anexos por Blob/S3/Supabase Storage.

## Deploy do frontend

```bash
npx vercel --prod
```

Produção: https://squadpulse-zappts.vercel.app
