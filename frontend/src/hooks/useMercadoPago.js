import { useState, useCallback } from 'react';
import { mpService } from '../services/mercadopago';

export function useMercadoPago() {
  const [transacoes, setTransacoes] = useState([]);
  const [saldo, setSaldo] = useState({ disponivel: 0, pendente: 0, total: 0 });
  const [loading, setLoading] = useState(false);
  const [sincronizando, setSincronizando] = useState(false);

  const carregarTransacoes = useCallback(async (dias = 30) => {
    try {
      setLoading(true);
      const data = await mpService.buscarTransacoes(dias);
      setTransacoes(data);
    } catch (err) {
      console.error('Erro ao carregar transacoes:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const carregarSaldo = useCallback(async () => {
    try {
      const data = await mpService.obterSaldo();
      setSaldo(data);
    } catch (err) {
      console.error('Erro ao carregar saldo:', err);
    }
  }, []);

  const sincronizarDespesas = async () => {
    try {
      setSincronizando(true);
      const resultado = await mpService.sincronizarDespesas();
      await carregarTransacoes();
      return resultado;
    } catch (err) {
      console.error('Erro ao sincronizar:', err);
      return { novas_despesas: 0, total_processadas: 0 };
    } finally {
      setSincronizando(false);
    }
  };

  const categorizarGasto = async (descricao) => {
    return await mpService.categorizarGasto(descricao);
  };

  // Calculos
  const totalEntradas = transacoes
    .filter(t => t.tipo === 'entrada' && t.status === 'approved')
    .reduce((acc, t) => acc + t.valor, 0);

  const totalSaidas = transacoes
    .filter(t => t.tipo === 'saida' && t.status === 'approved')
    .reduce((acc, t) => acc + t.valor, 0);

  const transacoesPorCategoria = transacoes.reduce((acc, t) => {
    const cat = t.categoria || 'Outros';
    if (!acc[cat]) acc[cat] = { total: 0, quantidade: 0 };
    acc[cat].total += t.valor;
    acc[cat].quantidade += 1;
    return acc;
  }, {});

  return {
    transacoes,
    saldo,
    loading,
    sincronizando,
    totalEntradas,
    totalSaidas,
    transacoesPorCategoria,
    carregarTransacoes,
    carregarSaldo,
    sincronizarDespesas,
    categorizarGasto
  };
}

export default useMercadoPago;
