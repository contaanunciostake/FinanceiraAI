import React, { useState } from 'react';
import { Receipt, Plus, Trash2 } from 'lucide-react';

const despesasIniciais = [
  { id: 2, categoria: 'Transporte', descricao: 'Combustivel', valor: 800, tipo: 'variavel', ativo: true },
  { id: 3, categoria: 'Moradia', descricao: 'Aluguel', valor: 600, tipo: 'fixa', ativo: true },
  { id: 4, categoria: 'Alimentacao', descricao: 'Supermercado', valor: 1200, tipo: 'variavel', ativo: true },
  { id: 5, categoria: 'Lazer', descricao: 'Saidas com a Mulher', valor: 800, tipo: 'variavel', ativo: true },
  { id: 6, categoria: 'Poupanca', descricao: 'Estetica', valor: 1500, tipo: 'investimento', ativo: true }
];

const categorias = ['Transporte', 'Moradia', 'Alimentacao', 'Lazer', 'Saude', 'Educacao', 'Poupanca', 'Outros'];

function Despesas({ user }) {
  const primeiroNome = user?.nome?.split(' ')[0] || 'Usuario';
  const [despesas, setDespesas] = useState(despesasIniciais);
  const [novaDespesa, setNovaDespesa] = useState({ categoria: 'Outros', descricao: '', valor: 0, tipo: 'variavel' });

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const adicionarDespesa = () => {
    if (novaDespesa.descricao && novaDespesa.valor > 0) {
      setDespesas([...despesas, { id: Date.now(), ...novaDespesa, ativo: true }]);
      setNovaDespesa({ categoria: 'Outros', descricao: '', valor: 0, tipo: 'variavel' });
    }
  };

  const removerDespesa = (id) => {
    setDespesas(despesas.filter(d => d.id !== id));
  };

  const toggleDespesa = (id) => {
    setDespesas(despesas.map(d =>
      d.id === id ? { ...d, ativo: !d.ativo } : d
    ));
  };

  const totalDespesas = despesas.filter(d => d.ativo).reduce((acc, d) => acc + d.valor, 0);

  const despesasPorCategoria = categorias.map(cat => ({
    categoria: cat,
    despesas: despesas.filter(d => d.categoria === cat && d.ativo)
  })).filter(g => g.despesas.length > 0);

  return (
    <div className="space-y-4">
      <div className="bg-slate-800/70 backdrop-blur-sm border border-slate-700 rounded-2xl p-4 shadow-xl">
        <h2 className="text-lg font-bold mb-3 text-red-400 flex items-center gap-2">
          <div className="p-1.5 bg-red-500/20 rounded-lg">
            <Receipt size={18} className="text-red-400" />
          </div>
          Despesas - {primeiroNome}
        </h2>

        {despesasPorCategoria.map(grupo => (
          <div key={grupo.categoria} className="mb-3">
            <h3 className="font-semibold text-sm mb-2 text-gray-300">{grupo.categoria}</h3>
            <div className="space-y-2">
              {grupo.despesas.map(despesa => (
                <div key={despesa.id} className="flex justify-between items-center p-3 bg-red-900/20 border border-red-800/30 rounded-lg">
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={despesa.ativo}
                      onChange={() => toggleDespesa(despesa.id)}
                      className="rounded"
                    />
                    <div>
                      <p className="font-semibold text-sm">{despesa.descricao}</p>
                      <p className="text-xs text-gray-400">{despesa.tipo}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-red-400">{formatarMoeda(despesa.valor)}</span>
                    <button onClick={() => removerDespesa(despesa.id)} className="text-red-400 p-1">
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}

        <div className="p-3 bg-red-900/30 border border-red-700 rounded-lg mb-4">
          <div className="flex justify-between items-center">
            <span className="font-semibold">Total</span>
            <span className="text-xl font-bold text-red-400">{formatarMoeda(totalDespesas)}</span>
          </div>
        </div>

        <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600">
          <h3 className="font-semibold text-sm mb-2">Nova Despesa</h3>
          <div className="space-y-2">
            <select
              value={novaDespesa.categoria}
              onChange={(e) => setNovaDespesa({ ...novaDespesa, categoria: e.target.value })}
              className="w-full bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
            >
              {categorias.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            <input
              type="text"
              placeholder="Descricao"
              value={novaDespesa.descricao}
              onChange={(e) => setNovaDespesa({ ...novaDespesa, descricao: e.target.value })}
              className="w-full bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                placeholder="Valor"
                value={novaDespesa.valor || ''}
                onChange={(e) => setNovaDespesa({ ...novaDespesa, valor: Number(e.target.value) })}
                className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              />
              <select
                value={novaDespesa.tipo}
                onChange={(e) => setNovaDespesa({ ...novaDespesa, tipo: e.target.value })}
                className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              >
                <option value="fixa">Fixa</option>
                <option value="variavel">Variavel</option>
                <option value="investimento">Poupanca</option>
              </select>
            </div>
            <button onClick={adicionarDespesa} className="w-full bg-red-600 hover:bg-red-500 rounded px-4 py-2 flex items-center justify-center gap-2 text-sm font-semibold">
              <Plus size={14} /> Adicionar
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Despesas;
