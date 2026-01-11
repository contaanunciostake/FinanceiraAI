import React, { useState } from 'react';
import { TrendingUp, Plus, Trash2 } from 'lucide-react';

const meses = ['Janeiro', 'Fevereiro', 'Marco', 'Abril', 'Maio', 'Junho',
               'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];

const receitasBase = [
  { id: 1, descricao: 'Cliente 60k - Implementacao', valorBruto: 60000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: true },
  { id: 2, descricao: 'Cliente 60k - Mensalidade', valorBruto: 5086, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: true },
  { id: 3, descricao: 'Cliente 14k - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: true }
];

const receitasMetas = [
  { id: 4, descricao: 'Cliente 2 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 5, descricao: 'Cliente 2 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 6, descricao: 'Cliente 3 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 7, descricao: 'Cliente 3 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 8, descricao: 'Cliente 4 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 9, descricao: 'Cliente 4 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
];

function Receitas({ mes, ano, mostrarMetas }) {
  const [receitasCustom, setReceitasCustom] = useState([]);
  const [novaReceita, setNovaReceita] = useState({ descricao: '', valorBruto: 0, imposto: 0.05, tipo: 'mensal' });

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const getReceitasAtivas = () => {
    return [...receitasBase, ...(mostrarMetas ? receitasMetas : []), ...receitasCustom];
  };

  const adicionarReceita = () => {
    if (novaReceita.descricao && novaReceita.valorBruto > 0) {
      setReceitasCustom([...receitasCustom, {
        id: Date.now(),
        ...novaReceita,
        dataInicio: `${ano}-${String(mes + 1).padStart(2, '0')}-01`,
        base: false
      }]);
      setNovaReceita({ descricao: '', valorBruto: 0, imposto: 0.05, tipo: 'mensal' });
    }
  };

  const removerReceita = (id) => {
    setReceitasCustom(receitasCustom.filter(r => r.id !== id));
  };

  const calcularTotal = () => {
    let total = 0;
    getReceitasAtivas().forEach(receita => {
      const dataInicio = new Date(receita.dataInicio);
      if (receita.tipo === 'unica') {
        if (dataInicio.getMonth() === mes && dataInicio.getFullYear() === ano) {
          total += receita.valorBruto;
        }
      } else {
        const mesesDesdeInicio = (ano - dataInicio.getFullYear()) * 12 + (mes - dataInicio.getMonth());
        if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
          total += receita.valorBruto;
        }
      }
    });
    return total;
  };

  return (
    <div className="space-y-4">
      <div className="bg-slate-800/70 backdrop-blur-sm border border-slate-700 rounded-2xl p-4 shadow-xl">
        <h2 className="text-lg font-bold mb-3 text-green-400 flex items-center gap-2">
          <div className="p-1.5 bg-green-500/20 rounded-lg">
            <TrendingUp size={18} className="text-green-400" />
          </div>
          Receitas - {meses[mes]}/{ano}
        </h2>

        <div className="p-3 bg-green-900/30 border border-green-700 rounded-lg mb-4">
          <div className="flex justify-between items-center">
            <span className="font-semibold">Total do Mes</span>
            <span className="text-xl font-bold text-green-400">{formatarMoeda(calcularTotal())}</span>
          </div>
        </div>

        <div className="space-y-2 mb-4 max-h-80 overflow-y-auto">
          {getReceitasAtivas().map(receita => {
            const dataInicio = new Date(receita.dataInicio);
            const mesesDesdeInicio = (ano - dataInicio.getFullYear()) * 12 + (mes - dataInicio.getMonth());
            const ativa = receita.tipo === 'unica'
              ? (dataInicio.getMonth() === mes && dataInicio.getFullYear() === ano)
              : (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses));

            const valorBruto = ativa ? receita.valorBruto : 0;

            return (
              <div
                key={receita.id}
                className={`p-3 rounded-lg border ${ativa ? 'bg-green-900/30 border-green-700' : 'bg-slate-700/30 border-slate-600 opacity-50'}`}
              >
                <div className="flex justify-between items-center">
                  <div>
                    <p className="font-semibold text-sm">{receita.descricao}</p>
                    <p className="text-xs text-gray-400">
                      {receita.tipo === 'unica' ? 'Unica' : 'Mensal'} | Imposto: {(receita.imposto * 100).toFixed(0)}%
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-green-400">{formatarMoeda(valorBruto)}</span>
                    {!receita.base && (
                      <button onClick={() => removerReceita(receita.id)} className="p-1 text-red-400">
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600">
          <h3 className="font-semibold text-sm mb-2">Nova Receita</h3>
          <div className="space-y-2">
            <input
              type="text"
              placeholder="Descricao"
              value={novaReceita.descricao}
              onChange={(e) => setNovaReceita({ ...novaReceita, descricao: e.target.value })}
              className="w-full bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                placeholder="Valor"
                value={novaReceita.valorBruto || ''}
                onChange={(e) => setNovaReceita({ ...novaReceita, valorBruto: Number(e.target.value) })}
                className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              />
              <select
                value={novaReceita.tipo}
                onChange={(e) => setNovaReceita({ ...novaReceita, tipo: e.target.value })}
                className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              >
                <option value="mensal">Mensal</option>
                <option value="unica">Unica</option>
              </select>
            </div>
            <button onClick={adicionarReceita} className="w-full bg-green-600 hover:bg-green-500 rounded px-4 py-2 flex items-center justify-center gap-2 text-sm font-semibold">
              <Plus size={14} /> Adicionar
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Receitas;
