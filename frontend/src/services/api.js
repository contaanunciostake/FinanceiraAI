import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor para adicionar token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Interceptor para tratar erros
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth
export const authService = {
  login: (email, senha) => api.post('/auth/login', { email, senha }),
  register: (nome, email, senha) => api.post('/auth/register', { nome, email, senha }),
  getMe: () => api.get('/auth/me'),
  updateMPToken: (token) => api.put('/auth/update-mp-token', { token }),
};

// Receitas
export const receitasService = {
  getAll: (mes, ano) => api.get('/receitas', { params: { mes, ano } }),
  create: (data) => api.post('/receitas', data),
  update: (id, data) => api.put(`/receitas/${id}`, data),
  delete: (id) => api.delete(`/receitas/${id}`),
  getResumo: (ano) => api.get('/receitas/resumo', { params: { ano } }),
};

// Despesas
export const despesasService = {
  getAll: (mes, ano, categoria) => api.get('/expenses', { params: { mes, ano, categoria } }),
  create: (data) => api.post('/expenses', data),
  update: (id, data) => api.put(`/expenses/${id}`, data),
  delete: (id) => api.delete(`/expenses/${id}`),
  getResumo: (mes, ano) => api.get('/expenses/resumo', { params: { mes, ano } }),
  getCategorias: () => api.get('/expenses/categorias'),
};

// Clientes
export const clientesService = {
  getAll: (ativos, metas) => api.get('/clientes', { params: { ativos, metas } }),
  create: (data) => api.post('/clientes', data),
  update: (id, data) => api.put(`/clientes/${id}`, data),
  delete: (id) => api.delete(`/clientes/${id}`),
  getResumo: () => api.get('/clientes/resumo'),
  converterMeta: (id) => api.post(`/clientes/converter-meta/${id}`),
};

// Investimentos
export const investimentosService = {
  getAll: () => api.get('/investments'),
  create: (data) => api.post('/investments', data),
  update: (id, data) => api.put(`/investments/${id}`, data),
  delete: (id) => api.delete(`/investments/${id}`),
  getCotacao: (ticker) => api.get(`/investments/cotacao/${ticker}`),
  getHistorico: (ticker, periodo) => api.get(`/investments/historico/${ticker}`, { params: { periodo } }),
  getAnaliseCarteira: () => api.get('/investments/analise-carteira'),
  atualizarCotacoes: () => api.post('/investments/atualizar-cotacoes'),
  getAnaliseIA: (id) => api.get(`/investments/analise-ia/${id}`),
  getSugestoes: (perfil, valor) => api.get('/investments/sugestoes', { params: { perfil, valor } }),
  getCarteiraIdeal: (patrimonio, objetivos) => api.post('/investments/carteira-ideal', { patrimonio, objetivos }),
};

// Mercado Pago
export const mercadoPagoService = {
  getTransacoes: (dias) => api.get('/mercadopago/transacoes', { params: { dias } }),
  sincronizar: () => api.post('/mercadopago/sincronizar'),
  getSaldo: () => api.get('/mercadopago/saldo'),
  categorizar: (descricao) => api.post('/mercadopago/categorizar', { descricao }),
};

// Claude AI
export const aiService = {
  analisar: (ticker, dados_mercado) => api.post('/ai/analisar', { ticker, dados_mercado }),
  getSugestoes: (perfil, valor) => api.get('/ai/sugestoes', { params: { perfil, valor } }),
  getCarteiraIdeal: (patrimonio, objetivos) => api.post('/ai/carteira-ideal', { patrimonio, objetivos }),
  getDicaDiaria: () => api.get('/ai/dica-diaria'),
  getAnaliseFinanceira: () => api.get('/ai/analise-financeira'),
};

// Health Check
export const healthCheck = () => api.get('/health');

export default api;
