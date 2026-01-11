import { useState, useEffect, useCallback } from 'react';
import { investimentosService } from '../services/api';

export function useInvestments() {
  const [investimentos, setInvestimentos] = useState([]);
  const [analiseCarteira, setAnaliseCarteira] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const carregarInvestimentos = useCallback(async () => {
    try {
      setLoading(true);
      const response = await investimentosService.getAll();
      setInvestimentos(response.data);
      setError(null);
    } catch (err) {
      setError('Erro ao carregar investimentos');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  const carregarAnaliseCarteira = useCallback(async () => {
    try {
      const response = await investimentosService.getAnaliseCarteira();
      setAnaliseCarteira(response.data);
    } catch (err) {
      console.error('Erro ao carregar analise:', err);
    }
  }, []);

  const adicionarInvestimento = async (dados) => {
    try {
      const response = await investimentosService.create(dados);
      setInvestimentos([...investimentos, response.data]);
      return response.data;
    } catch (err) {
      setError('Erro ao adicionar investimento');
      throw err;
    }
  };

  const atualizarInvestimento = async (id, dados) => {
    try {
      const response = await investimentosService.update(id, dados);
      setInvestimentos(investimentos.map(inv =>
        inv.id === id ? response.data : inv
      ));
      return response.data;
    } catch (err) {
      setError('Erro ao atualizar investimento');
      throw err;
    }
  };

  const removerInvestimento = async (id) => {
    try {
      await investimentosService.delete(id);
      setInvestimentos(investimentos.filter(inv => inv.id !== id));
    } catch (err) {
      setError('Erro ao remover investimento');
      throw err;
    }
  };

  const atualizarCotacoes = async () => {
    try {
      setLoading(true);
      await investimentosService.atualizarCotacoes();
      await carregarInvestimentos();
      await carregarAnaliseCarteira();
    } catch (err) {
      setError('Erro ao atualizar cotacoes');
    } finally {
      setLoading(false);
    }
  };

  const obterAnaliseIA = async (id) => {
    try {
      const response = await investimentosService.getAnaliseIA(id);
      return response.data;
    } catch (err) {
      console.error('Erro ao obter analise IA:', err);
      return null;
    }
  };

  useEffect(() => {
    carregarInvestimentos();
    carregarAnaliseCarteira();
  }, [carregarInvestimentos, carregarAnaliseCarteira]);

  // Calculos derivados
  const totalInvestido = investimentos.reduce((acc, inv) => acc + inv.valor_investido, 0);
  const totalAtual = investimentos.reduce((acc, inv) => acc + (inv.quantidade_cotas * inv.preco_atual), 0);
  const lucroTotal = totalAtual - totalInvestido;
  const roiTotal = totalInvestido > 0 ? (lucroTotal / totalInvestido) * 100 : 0;

  return {
    investimentos,
    analiseCarteira,
    loading,
    error,
    totalInvestido,
    totalAtual,
    lucroTotal,
    roiTotal,
    carregarInvestimentos,
    carregarAnaliseCarteira,
    adicionarInvestimento,
    atualizarInvestimento,
    removerInvestimento,
    atualizarCotacoes,
    obterAnaliseIA
  };
}

export default useInvestments;
