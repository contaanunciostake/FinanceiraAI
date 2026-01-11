# FinanceiraAI - Sistema de Gestao Financeira Inteligente

Sistema completo de gestao financeira pessoal e empresarial com integracao Claude AI, Mercado Pago e audio motivacional via ElevenLabs.

## Funcionalidades

- Dashboard com visao geral financeira
- Gestao de clientes com auto-aprovacao via PIX
- Controle de receitas e despesas
- Modulo de investimentos com analise IA
- Integracao Mercado Pago para sincronizacao automatica
- Push notifications em tempo real
- Audio motivacional com ElevenLabs
- Graficos e relatorios

## Tecnologias

### Frontend
- React 18 + Vite
- Tailwind CSS
- Recharts (graficos)
- Framer Motion (animacoes)
- Lucide React (icones)
- Zustand (estado)
- PWA com Push Notifications

### Backend
- Python 3.11 + Flask
- SQLAlchemy + PostgreSQL
- Flask-JWT-Extended (autenticacao)
- Anthropic SDK (Claude AI)
- Mercado Pago SDK
- ElevenLabs SDK (audio)
- WebPush (notificacoes)

## Configuracao

### Variaveis de Ambiente

Copie `.env.example` para `.env` e configure:

```env
# Database (Render PostgreSQL)
DATABASE_URL=postgresql://user:pass@host:5432/financeiraai

# Chaves secretas
SECRET_KEY=sua-chave-secreta
JWT_SECRET_KEY=jwt-secret-key

# Claude AI
ANTHROPIC_API_KEY=sk-ant-xxxxx

# Mercado Pago
MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxx

# ElevenLabs
ELEVENLABS_API_KEY=sk_xxxxx
ELEVENLABS_VOICE_ID=XrExE9yKIg1WjnnlVkGX

# Push Notifications
VAPID_PUBLIC_KEY=xxxxx
VAPID_PRIVATE_KEY=xxxxx
VAPID_EMAIL=admin@financeiraai.com
```

## Desenvolvimento Local

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Com Docker

```bash
docker-compose up -d
```

## Deploy no Render

1. Crie uma conta no [Render](https://render.com)
2. Conecte seu repositorio GitHub
3. Crie um novo "Blueprint" usando o arquivo `render.yaml`
4. Configure as variaveis de ambiente no dashboard:
   - `ANTHROPIC_API_KEY`
   - `MERCADOPAGO_ACCESS_TOKEN`
   - `ELEVENLABS_API_KEY`
   - `VAPID_PUBLIC_KEY` e `VAPID_PRIVATE_KEY`
5. O banco PostgreSQL sera criado automaticamente

### URLs apos deploy

- API: `https://financeiraai-api.onrender.com`
- Frontend: `https://financeiraai-frontend.onrender.com`

## Estrutura do Projeto

```
FinanceiraAI/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Clientes.jsx
│   │   │   ├── Receitas.jsx
│   │   │   ├── Despesas.jsx
│   │   │   ├── Investimentos.jsx
│   │   │   ├── Resumo.jsx
│   │   │   ├── MobileNav.jsx
│   │   │   ├── MotivationalBanner.jsx
│   │   │   └── Charts/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app.py
│   ├── models.py
│   ├── database.py
│   ├── routes/
│   ├── services/
│   └── requirements.txt
├── docker-compose.yml
├── render.yaml
└── README.md
```

## API Endpoints

### Autenticacao
- `POST /api/auth/register` - Registro
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Usuario atual

### Receitas
- `GET /api/receitas` - Listar
- `POST /api/receitas` - Criar
- `PUT /api/receitas/:id` - Atualizar
- `DELETE /api/receitas/:id` - Remover
- `GET /api/receitas/resumo` - Resumo anual

### Despesas
- `GET /api/expenses` - Listar
- `POST /api/expenses` - Criar
- `PUT /api/expenses/:id` - Atualizar
- `DELETE /api/expenses/:id` - Remover
- `GET /api/expenses/resumo` - Resumo mensal

### Clientes
- `GET /api/clientes` - Listar
- `POST /api/clientes` - Criar
- `PUT /api/clientes/:id` - Atualizar
- `DELETE /api/clientes/:id` - Remover
- `GET /api/clientes/em-analise` - Listar em analise
- `POST /api/clientes/:id/aprovar` - Aprovar cliente
- `POST /api/clientes/:id/rejeitar` - Rejeitar cliente
- `POST /api/clientes/converter-meta/:id` - Converter meta
- `GET /api/clientes/cobrancas` - Listar cobrancas
- `POST /api/clientes/cobrancas/:id/pagar` - Pagar cobranca

### Investimentos
- `GET /api/investments` - Listar
- `POST /api/investments` - Criar
- `PUT /api/investments/:id` - Atualizar
- `DELETE /api/investments/:id` - Remover
- `GET /api/investments/cotacao/:ticker` - Cotacao
- `POST /api/investments/atualizar-cotacoes` - Atualizar todas
- `GET /api/investments/analise-ia/:id` - Analise IA
- `GET /api/investments/analise-carteira` - Analise da carteira

### Mercado Pago
- `GET /api/mercadopago/transacoes` - Transacoes
- `POST /api/mercadopago/sincronizar` - Sincronizar despesas
- `GET /api/mercadopago/saldo` - Saldo
- `POST /api/mercadopago/webhook` - Webhook (auto-aprovacao)

### Audio
- `GET /api/audio/relatorio` - Relatorio em audio
- `GET /api/audio/saldo` - Saldo em audio
- `GET /api/audio/boas-vindas` - Boas vindas em audio

### Claude AI
- `POST /api/ai/analisar` - Analisar investimento
- `GET /api/ai/sugestoes` - Sugestoes
- `POST /api/ai/carteira-ideal` - Carteira ideal
- `GET /api/ai/dica-diaria` - Dica do dia

## Licenca

MIT
