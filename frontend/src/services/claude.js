import { aiService } from './api';

export const claudeService = {
  async analisarInvestimento(ticker, dadosMercado) {
    try {
      const response = await aiService.analisar(ticker, dadosMercado);
      return response.data;
    } catch (error) {
      console.error('Erro ao analisar investimento:', error);
      return {
        recomendacao: 'MANTER',
        score: 5,
        analise: 'Nao foi possivel obter analise. Verifique a conexao.',
        roi_estimado_12_meses: 0,
        riscos: ['Dados indisponiveis'],
        oportunidades: ['Dados indisponiveis']
      };
    }
  },

  async buscarSugestoes(perfilRisco, valorDisponivel) {
    try {
      const response = await aiService.getSugestoes(perfilRisco, valorDisponivel);
      return response.data;
    } catch (error) {
      console.error('Erro ao buscar sugestoes:', error);
      return {
        sugestoes: [],
        estrategia: 'Nao foi possivel obter sugestoes',
        roi_esperado_anual: 0
      };
    }
  },

  async obterCarteiraIdeal(patrimonio, objetivos) {
    try {
      const response = await aiService.getCarteiraIdeal(patrimonio, objetivos);
      return response.data;
    } catch (error) {
      console.error('Erro ao obter carteira ideal:', error);
      return null;
    }
  },

  async obterDicaDiaria() {
    try {
      const response = await aiService.getDicaDiaria();
      return response.data.dica;
    } catch (error) {
      console.error('Erro ao obter dica:', error);
      return 'Diversifique seus investimentos e mantenha uma reserva de emergencia.';
    }
  },

  async obterAnaliseFinanceira() {
    try {
      const response = await aiService.getAnaliseFinanceira();
      return response.data;
    } catch (error) {
      console.error('Erro ao obter analise financeira:', error);
      return null;
    }
  }
};

export default claudeService;
