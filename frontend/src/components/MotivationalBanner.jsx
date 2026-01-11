import React, { useState, useEffect } from 'react';
import { Trophy, Settings, X, Check, Target } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useMotivation } from '../hooks/useMotivation';

const API_URL = window.location.hostname === 'localhost'
  ? 'http://localhost:5000'
  : `http://${window.location.hostname}:5000`;

function MotivationalBanner({ user, mesAtual = 0, liquidezAnualData = null }) {
  const nome = user?.nome?.split(' ')[0] || 'Usuario';
  const { fraseDodia } = useMotivation(nome);

  // Estado para meta configuravel
  const [meta, setMeta] = useState(1000000);
  const [metaDescricao, setMetaDescricao] = useState('Primeiro milhao');
  const [showMetaModal, setShowMetaModal] = useState(false);
  const [tempMeta, setTempMeta] = useState(1000000);
  const [tempDescricao, setTempDescricao] = useState('Primeiro milhao');
  const [loading, setLoading] = useState(false);

  // Carregar meta do backend
  useEffect(() => {
    const carregarMeta = async () => {
      const token = localStorage.getItem('token');
      if (!token) return;

      try {
        const response = await fetch(`${API_URL}/api/audio/config`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
          const data = await response.json();
          if (data.meta_valor) setMeta(data.meta_valor);
          if (data.meta_descricao) setMetaDescricao(data.meta_descricao);
        }
      } catch (error) {
        console.error('Erro ao carregar meta:', error);
      }
    };
    carregarMeta();
  }, []);

  const abrirModalMeta = () => {
    setTempMeta(meta);
    setTempDescricao(metaDescricao);
    setShowMetaModal(true);
  };

  const salvarMeta = async () => {
    const token = localStorage.getItem('token');
    if (!token) {
      setShowMetaModal(false);
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/audio/config/meta`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          valor: tempMeta,
          descricao: tempDescricao
        })
      });

      if (response.ok) {
        setMeta(tempMeta);
        setMetaDescricao(tempDescricao);
      }
    } catch (error) {
      console.error('Erro ao salvar meta:', error);
    } finally {
      setLoading(false);
      setShowMetaModal(false);
    }
  };

  // Metas pre-definidas para selecao rapida
  const metasPreDefinidas = [
    { valor: 100000, label: 'R$ 100 mil', descricao: 'Primeiro 100 mil' },
    { valor: 500000, label: 'R$ 500 mil', descricao: 'Meio milhao' },
    { valor: 1000000, label: 'R$ 1 milhao', descricao: 'Primeiro milhao' },
    { valor: 2000000, label: 'R$ 2 milhoes', descricao: 'Dois milhoes' },
    { valor: 5000000, label: 'R$ 5 milhoes', descricao: 'Cinco milhoes' },
    { valor: 10000000, label: 'R$ 10 milhoes', descricao: 'Dez milhoes' },
  ];

  // Calcular patrimonio acumulado ate o mes atual (salario 25% * meses)
  const calcularPatrimonioAcumulado = () => {
    if (!liquidezAnualData) return 0;

    // Calcula o valor acumulado ate o mes atual
    // Cada mes o socio recebe 25% da liquidez mensal da empresa
    let acumulado = 0;
    const receitas = liquidezAnualData.receitas || [];

    for (let m = 0; m <= mesAtual; m++) {
      let liquidoMes = 0;

      receitas.forEach(receita => {
        const dataInicio = new Date(receita.dataInicio);
        let valorMes = 0;

        if (receita.tipo === 'unica') {
          if (dataInicio.getMonth() === m && dataInicio.getFullYear() === 2026) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        } else if (receita.tipo === 'mensal') {
          const mesesDesdeInicio = (2026 - dataInicio.getFullYear()) * 12 + (m - dataInicio.getMonth());
          if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        }

        liquidoMes += valorMes;
      });

      // 25% para cada socio
      acumulado += liquidoMes * 0.25;
    }

    return acumulado;
  };

  // Projecao ate dezembro de 2026
  const calcularProjecaoAnual = () => {
    if (!liquidezAnualData) return 0;

    let totalAnual = 0;
    const receitas = liquidezAnualData.receitas || [];

    for (let m = 0; m < 12; m++) {
      let liquidoMes = 0;

      receitas.forEach(receita => {
        const dataInicio = new Date(receita.dataInicio);
        let valorMes = 0;

        if (receita.tipo === 'unica') {
          if (dataInicio.getMonth() === m && dataInicio.getFullYear() === 2026) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        } else if (receita.tipo === 'mensal') {
          const mesesDesdeInicio = (2026 - dataInicio.getFullYear()) * 12 + (m - dataInicio.getMonth());
          if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        }

        liquidoMes += valorMes;
      });

      totalAnual += liquidoMes * 0.25;
    }

    return totalAnual;
  };

  const patrimonioAcumulado = calcularPatrimonioAcumulado();
  const projecaoAnual = calcularProjecaoAnual();

  const calcularProgressoMilhao = () => {
    const falta = meta - projecaoAnual;
    const percentual = (projecaoAnual / meta) * 100;

    // Proxima meta (dobra a meta atual)
    const proximaMeta = meta * 2;

    if (falta <= 0) {
      return {
        atingido: true,
        patrimonioAtual: projecaoAnual,
        acumuladoAteMes: patrimonioAcumulado,
        meta,
        proximaMeta,
        faltaProximaMeta: proximaMeta - projecaoAnual,
        percentualProximaMeta: (projecaoAnual / proximaMeta) * 100
      };
    }

    return {
      atingido: false,
      patrimonioAtual: projecaoAnual,
      acumuladoAteMes: patrimonioAcumulado,
      falta,
      percentual: Math.min(percentual, 100),
      meta
    };
  };

  const progressoMilhao = calcularProgressoMilhao();

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL'
    }).format(valor);
  };

  return (
    <div className="bg-gradient-to-r from-purple-900/50 via-blue-900/50 to-emerald-900/50 border border-purple-500/30 rounded-2xl p-4 mb-4 shadow-xl">
      <div className="flex items-start gap-3 mb-3">
        <span className="text-3xl">{fraseDodia.emoji}</span>
        <p className="text-sm text-gray-200 leading-relaxed flex-1">{fraseDodia.texto}</p>
      </div>

      {/* Progresso para a Meta */}
      <div className="bg-slate-800/50 rounded-xl p-3 border border-slate-700">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <Trophy size={18} className="text-yellow-400" />
            <span className="text-sm font-semibold">
              {progressoMilhao.atingido ? 'Meta atingida!' : metaDescricao}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-400">Meta: {formatarMoeda(meta)}</span>
            <button
              onClick={abrirModalMeta}
              className="p-1.5 text-gray-400 hover:text-emerald-400 hover:bg-emerald-500/20 rounded-lg transition-all"
              title="Configurar meta"
            >
              <Settings size={14} />
            </button>
          </div>
        </div>

        {progressoMilhao.atingido ? (
          <div>
            <p className="text-emerald-400 text-sm mb-2">
              Meta alcancada! Proxima: {formatarMoeda(progressoMilhao.proximaMeta)}
            </p>
            <div className="w-full bg-slate-700 rounded-full h-3">
              <div
                className="bg-gradient-to-r from-emerald-500 to-cyan-500 h-3 rounded-full transition-all duration-1000"
                style={{ width: `${Math.min(progressoMilhao.percentualProximaMeta, 100)}%` }}
              />
            </div>
            <p className="text-xs text-gray-400 mt-1">
              Faltam {formatarMoeda(progressoMilhao.faltaProximaMeta)} para proxima meta
            </p>
          </div>
        ) : (
          <div>
            <div className="flex justify-between text-xs text-gray-400 mb-1">
              <span>Acumulado: {formatarMoeda(progressoMilhao.acumuladoAteMes)}</span>
              <span>Projecao Dez/26: {formatarMoeda(progressoMilhao.patrimonioAtual)}</span>
            </div>
            <div className="w-full bg-slate-700 rounded-full h-3 mb-2">
              <div
                className="bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500 h-3 rounded-full transition-all duration-1000 animate-pulse"
                style={{ width: `${Math.min(progressoMilhao.percentual, 100)}%` }}
              />
            </div>
            <div className="flex justify-between items-center">
              <span className="text-xs text-gray-400">{progressoMilhao.percentual.toFixed(1)}% da meta</span>
              <span className="text-sm font-bold text-yellow-400">
                Faltam {formatarMoeda(progressoMilhao.falta)}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Modal de Configuracao de Meta */}
      <AnimatePresence>
        {showMetaModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
            onClick={() => setShowMetaModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.9, opacity: 0, y: 20 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className="bg-gradient-to-br from-slate-800 to-slate-900 border border-slate-600 rounded-2xl p-5 w-full max-w-sm shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-5">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-xl bg-yellow-500/20">
                    <Target size={20} className="text-yellow-400" />
                  </div>
                  <div>
                    <h3 className="font-bold text-lg text-white">Definir Meta</h3>
                    <p className="text-xs text-gray-400">Configure seu objetivo financeiro</p>
                  </div>
                </div>
                <button
                  onClick={() => setShowMetaModal(false)}
                  className="p-2 text-gray-400 hover:text-white hover:bg-slate-700 rounded-lg transition-all"
                >
                  <X size={20} />
                </button>
              </div>

              {/* Metas pre-definidas */}
              <div className="mb-4">
                <label className="text-sm text-gray-400 mb-2 block">Selecao rapida</label>
                <div className="grid grid-cols-3 gap-2">
                  {metasPreDefinidas.map((m) => (
                    <button
                      key={m.valor}
                      onClick={() => {
                        setTempMeta(m.valor);
                        setTempDescricao(m.descricao);
                      }}
                      className={`p-2 rounded-xl text-xs font-medium transition-all ${
                        tempMeta === m.valor
                          ? 'bg-yellow-500/30 border-yellow-500 text-yellow-400 border'
                          : 'bg-slate-700/50 border-slate-600 text-gray-300 border hover:border-yellow-500/50'
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Meta personalizada */}
              <div className="space-y-3 mb-4">
                <div>
                  <label className="text-sm text-gray-400 mb-1 block">Valor da meta</label>
                  <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-sm">R$</span>
                    <input
                      type="number"
                      value={tempMeta || ''}
                      onChange={(e) => setTempMeta(Number(e.target.value))}
                      className="w-full bg-slate-700/50 border border-slate-600 rounded-xl pl-10 pr-4 py-3 text-white outline-none focus:border-yellow-500 focus:ring-1 focus:ring-yellow-500/50 transition-all"
                      placeholder="1000000"
                    />
                  </div>
                </div>
                <div>
                  <label className="text-sm text-gray-400 mb-1 block">Descricao</label>
                  <input
                    type="text"
                    value={tempDescricao}
                    onChange={(e) => setTempDescricao(e.target.value)}
                    className="w-full bg-slate-700/50 border border-slate-600 rounded-xl px-4 py-3 text-white outline-none focus:border-yellow-500 focus:ring-1 focus:ring-yellow-500/50 transition-all"
                    placeholder="Primeiro milhao"
                  />
                </div>
              </div>

              {/* Preview */}
              <div className="bg-slate-700/30 rounded-xl p-3 border border-slate-600/50 mb-4">
                <p className="text-xs text-gray-400 mb-1">Sua meta</p>
                <p className="text-lg font-bold text-yellow-400">{formatarMoeda(tempMeta || 0)}</p>
                <p className="text-sm text-gray-300">{tempDescricao || 'Meta financeira'}</p>
              </div>

              {/* Botoes */}
              <div className="flex gap-3">
                <button
                  onClick={() => setShowMetaModal(false)}
                  className="flex-1 px-4 py-3 bg-slate-700 hover:bg-slate-600 text-white rounded-xl font-medium transition-all flex items-center justify-center gap-2"
                >
                  <X size={16} />
                  Cancelar
                </button>
                <button
                  onClick={salvarMeta}
                  disabled={loading}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-yellow-600 to-yellow-500 hover:from-yellow-500 hover:to-yellow-400 text-white rounded-xl font-medium transition-all flex items-center justify-center gap-2 shadow-lg shadow-yellow-500/25 disabled:opacity-50"
                >
                  {loading ? (
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  ) : (
                    <Check size={16} />
                  )}
                  Salvar
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default MotivationalBanner;
