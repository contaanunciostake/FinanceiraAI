import { mercadoPagoService } from './api';

export const mpService = {
  async buscarTransacoes(dias = 30) {
    try {
      const response = await mercadoPagoService.getTransacoes(dias);
      return response.data;
    } catch (error) {
      console.error('Erro ao buscar transacoes:', error);
      return [];
    }
  },

  async sincronizarDespesas() {
    try {
      const response = await mercadoPagoService.sincronizar();
      return response.data;
    } catch (error) {
      console.error('Erro ao sincronizar:', error);
      return { novas_despesas: 0, total_processadas: 0 };
    }
  },

  async obterSaldo() {
    try {
      const response = await mercadoPagoService.getSaldo();
      return response.data;
    } catch (error) {
      console.error('Erro ao obter saldo:', error);
      return { disponivel: 0, pendente: 0, total: 0 };
    }
  },

  async categorizarGasto(descricao) {
    try {
      const response = await mercadoPagoService.categorizar(descricao);
      return response.data.categoria;
    } catch (error) {
      console.error('Erro ao categorizar:', error);
      return 'Outros';
    }
  }
};

export default mpService;
