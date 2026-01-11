import React, { useState } from 'react';
import { Users, Plus, Trash2, Edit3, X, Check } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import MotivationalBanner from './MotivationalBanner';

const clientesIniciais = [
  { id: 1, nome: 'Cliente 60k', valorImpl: 60000, valorMens: 5086, ativo: true, isMeta: false },
  { id: 2, nome: 'Cliente 14k', valorImpl: 14000, valorMens: 3056, ativo: true, isMeta: false },
];

const metasIniciais = [
  { id: 3, nome: 'Cliente 2', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 4, nome: 'Cliente 3', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 5, nome: 'Cliente 4', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 6, nome: 'Cliente 5', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 7, nome: 'Cliente 6', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 8, nome: 'Cliente 7', valorImpl: 40000, valorMens: 3056, isMeta: true },
  { id: 9, nome: 'Cliente 8', valorImpl: 40000, valorMens: 3056, isMeta: true },
];

function Clientes({ user, mes, mostrarMetas, setMostrarMetas }) {
  const [clientes, setClientes] = useState(clientesIniciais);
  const [metas, setMetas] = useState(metasIniciais);
  const [novoCliente, setNovoCliente] = useState({ nome: '', valorImpl: 0, valorMens: 0 });
  const [showForm, setShowForm] = useState(false);
  const [showMetaForm, setShowMetaForm] = useState(false);
  const [novaMeta, setNovaMeta] = useState({ nome: '', valorImpl: 0, valorMens: 0 });
  const [editingCliente, setEditingCliente] = useState(null);
  const [editForm, setEditForm] = useState({ nome: '', valorImpl: 0, valorMens: 0 });

  // Gerar dados de receita para o banner
  const gerarReceitasData = () => {
    const receitas = [];
    clientes.filter(c => c.ativo).forEach(c => {
      if (c.valorImpl > 0) {
        receitas.push({ valorBruto: c.valorImpl, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica' });
      }
      if (c.valorMens > 0) {
        receitas.push({ valorBruto: c.valorMens, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12 });
      }
    });
    if (mostrarMetas) {
      metas.forEach(m => {
        if (m.valorImpl > 0) {
          receitas.push({ valorBruto: m.valorImpl, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica' });
        }
        if (m.valorMens > 0) {
          receitas.push({ valorBruto: m.valorMens, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12 });
        }
      });
    }
    return { receitas };
  };

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const adicionarCliente = () => {
    if (novoCliente.nome && (novoCliente.valorImpl > 0 || novoCliente.valorMens > 0)) {
      setClientes([...clientes, {
        id: Date.now(),
        ...novoCliente,
        ativo: true,
        isMeta: false
      }]);
      setNovoCliente({ nome: '', valorImpl: 0, valorMens: 0 });
      setShowForm(false);
    }
  };

  const converterMeta = (meta) => {
    setMetas(metas.filter(m => m.id !== meta.id));
    setClientes([...clientes, { ...meta, ativo: true, isMeta: false }]);
  };

  const adicionarMeta = () => {
    if (novaMeta.nome && (novaMeta.valorImpl > 0 || novaMeta.valorMens > 0)) {
      setMetas([...metas, {
        id: Date.now(),
        ...novaMeta,
        isMeta: true
      }]);
      setNovaMeta({ nome: '', valorImpl: 0, valorMens: 0 });
      setShowMetaForm(false);
    }
  };

  const removerMeta = (id) => {
    setMetas(metas.filter(m => m.id !== id));
  };

  const removerCliente = (id) => {
    setClientes(clientes.filter(c => c.id !== id));
  };

  const iniciarEdicao = (cliente) => {
    setEditingCliente(cliente);
    setEditForm({
      nome: cliente.nome,
      valorImpl: cliente.valorImpl,
      valorMens: cliente.valorMens
    });
  };

  const salvarEdicao = () => {
    if (editingCliente) {
      if (editingCliente.isMeta) {
        setMetas(metas.map(m =>
          m.id === editingCliente.id
            ? { ...m, ...editForm }
            : m
        ));
      } else {
        setClientes(clientes.map(c =>
          c.id === editingCliente.id
            ? { ...c, ...editForm }
            : c
        ));
      }
      setEditingCliente(null);
    }
  };

  const cancelarEdicao = () => {
    setEditingCliente(null);
    setEditForm({ nome: '', valorImpl: 0, valorMens: 0 });
  };

  return (
    <div className="space-y-4">
      <MotivationalBanner user={user} mesAtual={mes || 0} liquidezAnualData={gerarReceitasData()} />

      <div className="bg-slate-800/70 backdrop-blur-sm border border-slate-700 rounded-2xl p-4 shadow-xl">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <div className="p-1.5 bg-blue-500/20 rounded-lg">
              <Users size={20} className="text-blue-400" />
            </div>
            Clientes Ativos
          </h2>
          <button
            onClick={() => setShowForm(!showForm)}
            className="p-2 bg-blue-600 rounded-lg hover:bg-blue-500 transition-all"
          >
            <Plus size={16} />
          </button>
        </div>

        {showForm && (
          <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600 mb-4">
            <h3 className="font-semibold text-sm mb-2">Novo Cliente</h3>
            <div className="space-y-2">
              <input
                type="text"
                placeholder="Nome do cliente"
                value={novoCliente.nome}
                onChange={(e) => setNovoCliente({ ...novoCliente, nome: e.target.value })}
                className="w-full bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="Implementacao"
                  value={novoCliente.valorImpl || ''}
                  onChange={(e) => setNovoCliente({ ...novoCliente, valorImpl: Number(e.target.value) })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                />
                <input
                  type="number"
                  placeholder="Mensalidade"
                  value={novoCliente.valorMens || ''}
                  onChange={(e) => setNovoCliente({ ...novoCliente, valorMens: Number(e.target.value) })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                />
              </div>
              <button
                onClick={adicionarCliente}
                className="w-full bg-green-600 hover:bg-green-500 rounded px-4 py-2 flex items-center justify-center gap-2 text-sm font-semibold"
              >
                <Plus size={14} /> Adicionar Cliente
              </button>
            </div>
          </div>
        )}

        <div className="mb-4">
          <h3 className="text-sm font-semibold text-green-400 mb-2">Confirmados</h3>
          <div className="space-y-2">
            {clientes.map(cliente => (
              <div key={cliente.id} className="p-3 rounded-lg bg-green-900/30 border border-green-700">
                <div className="flex justify-between items-center">
                  <div>
                    <p className="font-semibold text-sm">{cliente.nome}</p>
                    <p className="text-xs text-gray-400">
                      Impl: {formatarMoeda(cliente.valorImpl)} + Mens: {formatarMoeda(cliente.valorMens)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-green-400 text-xs bg-green-500/20 px-2 py-1 rounded">Ativo</span>
                    <button
                      onClick={() => iniciarEdicao(cliente)}
                      className="p-1.5 text-blue-400 hover:text-blue-300 hover:bg-blue-500/20 rounded transition-all"
                    >
                      <Edit3 size={14} />
                    </button>
                    <button
                      onClick={() => removerCliente(cliente.id)}
                      className="p-1.5 text-red-400 hover:text-red-300 hover:bg-red-500/20 rounded transition-all"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div>
          {/* Header Metas - Layout responsivo */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <h3 className="text-sm font-semibold text-yellow-400">Metas de Clientes</h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowMetaForm(!showMetaForm)}
                className="p-1.5 bg-yellow-600 rounded-lg hover:bg-yellow-500 transition-all"
                title="Adicionar meta"
              >
                <Plus size={14} />
              </button>
              <button
                onClick={() => setMostrarMetas(!mostrarMetas)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
                  mostrarMetas
                    ? 'bg-green-600 text-white'
                    : 'bg-slate-600 text-gray-300'
                }`}
              >
                <div className={`w-2 h-2 rounded-full ${mostrarMetas ? 'bg-white' : 'bg-gray-400'}`} />
                {mostrarMetas ? 'Incluir no calculo' : 'Nao incluir'}
              </button>
            </div>
          </div>

          {/* Form para nova meta */}
          {showMetaForm && (
            <div className="bg-yellow-900/20 rounded-lg p-3 border border-yellow-700/50 mb-3">
              <h4 className="font-semibold text-sm mb-2 text-yellow-400">Nova Meta</h4>
              <div className="space-y-2">
                <input
                  type="text"
                  placeholder="Nome do cliente meta"
                  value={novaMeta.nome}
                  onChange={(e) => setNovaMeta({ ...novaMeta, nome: e.target.value })}
                  className="w-full bg-slate-700 border border-yellow-600/50 rounded px-3 py-2 text-sm outline-none focus:border-yellow-500"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="number"
                    placeholder="Implementacao"
                    value={novaMeta.valorImpl || ''}
                    onChange={(e) => setNovaMeta({ ...novaMeta, valorImpl: Number(e.target.value) })}
                    className="bg-slate-700 border border-yellow-600/50 rounded px-3 py-2 text-sm outline-none focus:border-yellow-500"
                  />
                  <input
                    type="number"
                    placeholder="Mensalidade"
                    value={novaMeta.valorMens || ''}
                    onChange={(e) => setNovaMeta({ ...novaMeta, valorMens: Number(e.target.value) })}
                    className="bg-slate-700 border border-yellow-600/50 rounded px-3 py-2 text-sm outline-none focus:border-yellow-500"
                  />
                </div>
                <button
                  onClick={adicionarMeta}
                  className="w-full bg-yellow-600 hover:bg-yellow-500 rounded px-4 py-2 flex items-center justify-center gap-2 text-sm font-semibold"
                >
                  <Plus size={14} /> Adicionar Meta
                </button>
              </div>
            </div>
          )}

          {/* Lista de metas */}
          <div className="space-y-2">
            {metas.map(meta => (
              <div
                key={meta.id}
                className={`p-3 rounded-lg border transition-all ${mostrarMetas ? 'bg-yellow-900/20 border-yellow-700/50' : 'bg-slate-700/30 border-slate-600 opacity-50'}`}
              >
                {/* Layout mobile-first: empilhado em telas pequenas */}
                <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-sm">{meta.nome}</p>
                    <div className="flex flex-wrap gap-x-3 text-xs text-gray-400">
                      <span>Impl: {formatarMoeda(meta.valorImpl)}</span>
                      <span>Mens: {formatarMoeda(meta.valorMens)}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <span className={`text-xs px-2 py-1 rounded whitespace-nowrap ${mostrarMetas ? 'text-yellow-400 bg-yellow-500/20' : 'text-gray-400 bg-slate-500/20'}`}>
                      Meta
                    </span>
                    {mostrarMetas && (
                      <>
                        <button
                          onClick={() => iniciarEdicao({...meta, isMeta: true})}
                          className="p-1.5 text-blue-400 hover:text-blue-300 hover:bg-blue-500/20 rounded transition-all"
                          title="Editar"
                        >
                          <Edit3 size={14} />
                        </button>
                        <button
                          onClick={() => converterMeta(meta)}
                          className="text-xs bg-green-600 hover:bg-green-500 px-2 py-1 rounded whitespace-nowrap"
                        >
                          Confirmar
                        </button>
                        <button
                          onClick={() => removerMeta(meta.id)}
                          className="p-1.5 text-red-400 hover:text-red-300 hover:bg-red-500/20 rounded transition-all"
                          title="Remover"
                        >
                          <Trash2 size={14} />
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {metas.length === 0 && (
              <p className="text-center text-gray-500 text-sm py-4">
                Nenhuma meta cadastrada
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Modal de Edicao */}
      <AnimatePresence>
        {editingCliente && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
            onClick={cancelarEdicao}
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
                  <div className={`p-2 rounded-xl ${editingCliente.isMeta ? 'bg-yellow-500/20' : 'bg-emerald-500/20'}`}>
                    <Edit3 size={20} className={editingCliente.isMeta ? 'text-yellow-400' : 'text-emerald-400'} />
                  </div>
                  <div>
                    <h3 className="font-bold text-lg text-white">Editar {editingCliente.isMeta ? 'Meta' : 'Cliente'}</h3>
                    <p className="text-xs text-gray-400">Altere os dados abaixo</p>
                  </div>
                </div>
                <button
                  onClick={cancelarEdicao}
                  className="p-2 text-gray-400 hover:text-white hover:bg-slate-700 rounded-lg transition-all"
                >
                  <X size={20} />
                </button>
              </div>

              {/* Form */}
              <div className="space-y-4">
                <div>
                  <label className="text-sm text-gray-400 mb-1 block">Nome</label>
                  <input
                    type="text"
                    value={editForm.nome}
                    onChange={(e) => setEditForm({ ...editForm, nome: e.target.value })}
                    className="w-full bg-slate-700/50 border border-slate-600 rounded-xl px-4 py-3 text-white outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/50 transition-all"
                    placeholder="Nome do cliente"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-sm text-gray-400 mb-1 block">Implementacao</label>
                    <div className="relative">
                      <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-sm">R$</span>
                      <input
                        type="number"
                        value={editForm.valorImpl || ''}
                        onChange={(e) => setEditForm({ ...editForm, valorImpl: Number(e.target.value) })}
                        className="w-full bg-slate-700/50 border border-slate-600 rounded-xl pl-10 pr-4 py-3 text-white outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/50 transition-all"
                        placeholder="0"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="text-sm text-gray-400 mb-1 block">Mensalidade</label>
                    <div className="relative">
                      <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-sm">R$</span>
                      <input
                        type="number"
                        value={editForm.valorMens || ''}
                        onChange={(e) => setEditForm({ ...editForm, valorMens: Number(e.target.value) })}
                        className="w-full bg-slate-700/50 border border-slate-600 rounded-xl pl-10 pr-4 py-3 text-white outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/50 transition-all"
                        placeholder="0"
                      />
                    </div>
                  </div>
                </div>

                {/* Preview */}
                <div className="bg-slate-700/30 rounded-xl p-3 border border-slate-600/50">
                  <p className="text-xs text-gray-400 mb-1">Preview</p>
                  <p className="text-sm font-medium text-white">{editForm.nome || 'Nome do cliente'}</p>
                  <p className="text-xs text-gray-400">
                    Impl: {formatarMoeda(editForm.valorImpl || 0)} + Mens: {formatarMoeda(editForm.valorMens || 0)}
                  </p>
                </div>

                {/* Botoes */}
                <div className="flex gap-3 pt-2">
                  <button
                    onClick={cancelarEdicao}
                    className="flex-1 px-4 py-3 bg-slate-700 hover:bg-slate-600 text-white rounded-xl font-medium transition-all flex items-center justify-center gap-2"
                  >
                    <X size={16} />
                    Cancelar
                  </button>
                  <button
                    onClick={salvarEdicao}
                    className="flex-1 px-4 py-3 bg-gradient-to-r from-emerald-600 to-emerald-500 hover:from-emerald-500 hover:to-emerald-400 text-white rounded-xl font-medium transition-all flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/25"
                  >
                    <Check size={16} />
                    Salvar
                  </button>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default Clientes;
