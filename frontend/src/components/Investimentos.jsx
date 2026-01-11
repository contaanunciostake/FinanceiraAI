import React, { useState } from 'react';
import { LineChart, RefreshCw, Sparkles, ArrowUpRight, ArrowDownRight, Plus, Trash2, Target, TrendingUp } from 'lucide-react';

const investimentosIniciais = [
  { id: 1, tipo: 'FII', ticker: 'HGLG11', nome: 'CSHG Logistica', valorInvestido: 5000, cotas: 50, precoMedio: 100, precoAtual: 108, dividendoYield: 8.5, recomendacao: 'COMPRAR' },
  { id: 2, tipo: 'ACAO', ticker: 'ITUB4', nome: 'Itau Unibanco', valorInvestido: 3000, cotas: 100, precoMedio: 30, precoAtual: 32.50, dividendoYield: 6.2, recomendacao: 'MANTER' },
  { id: 3, tipo: 'FII', ticker: 'XPLG11', nome: 'XP Log', valorInvestido: 4000, cotas: 40, precoMedio: 100, precoAtual: 95, dividendoYield: 9.1, recomendacao: 'COMPRAR' },
  { id: 4, tipo: 'TESOURO', ticker: 'SELIC2029', nome: 'Tesouro Selic 2029', valorInvestido: 10000, cotas: 1, precoMedio: 10000, precoAtual: 10450, dividendoYield: 12.5, recomendacao: 'MANTER' },
];

const tiposInvestimento = ['ACAO', 'FII', 'RENDA_FIXA', 'CRIPTO', 'TESOURO'];

// Frases motivacionais para o primeiro milhao de investimentos
const frasesInvestimento = [
  "Cada real investido e um soldado trabalhando por voce 24/7!",
  "Warren Buffett comecou com pouco. Seu portfolio esta nascendo!",
  "Juros compostos: a oitava maravilha do mundo!",
  "Investir e plantar arvores que darao frutos por toda vida!",
  "Seu eu do futuro vai agradecer cada aporte de hoje!",
  "Dividendos sao o salario que voce nao precisa trabalhar pra ganhar!",
  "O mercado recompensa quem tem paciencia e consistencia!",
  "Sua carteira esta crescendo! Continue alimentando ela!",
  "FIIs pagando dividendos mensais = liberdade financeira!",
  "Cada mes que passa, seus investimentos trabalham mais por voce!",
];

function InvestmentMilestone({ totalAtual, totalInvestido }) {
  const meta = 1000000;
  const progresso = (totalAtual / meta) * 100;
  const falta = meta - totalAtual;
  const fraseIndex = Math.floor(Math.random() * frasesInvestimento.length);

  // Calcula projecao baseada no rendimento medio
  const rendimentoMedio = totalInvestido > 0 ? (totalAtual - totalInvestido) / totalInvestido : 0;
  const rendimentoMensal = 0.01; // Estimativa de 1% ao mes

  // Calcula quantos meses faltam para atingir 1 milhao com aportes de 2000/mes
  const aporteMensal = 2000;
  let valorProjetado = totalAtual;
  let mesesParaMeta = 0;
  while (valorProjetado < meta && mesesParaMeta < 600) { // max 50 anos
    valorProjetado = valorProjetado * (1 + rendimentoMensal) + aporteMensal;
    mesesParaMeta++;
  }

  const anosParaMeta = Math.floor(mesesParaMeta / 12);
  const mesesRestantes = mesesParaMeta % 12;

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  return (
    <div className="bg-gradient-to-br from-amber-900/40 via-orange-900/30 to-yellow-900/40 backdrop-blur-sm border border-amber-500/30 rounded-2xl p-4 shadow-xl">
      <div className="flex items-center gap-2 mb-3">
        <div className="p-2 bg-amber-500/20 rounded-lg">
          <Target size={20} className="text-amber-400" />
        </div>
        <div>
          <h3 className="font-bold text-amber-300">Primeiro Milhao em Investimentos</h3>
          <p className="text-xs text-amber-200/70">Meta focada no seu portfolio</p>
        </div>
      </div>

      {/* Progresso visual */}
      <div className="mb-4">
        <div className="flex justify-between text-sm mb-1">
          <span className="text-gray-300">Progresso</span>
          <span className="font-bold text-amber-400">{progresso.toFixed(2)}%</span>
        </div>
        <div className="h-4 bg-slate-700/50 rounded-full overflow-hidden border border-slate-600">
          <div
            className="h-full bg-gradient-to-r from-amber-500 via-orange-500 to-yellow-500 rounded-full transition-all duration-1000 relative"
            style={{ width: `${Math.min(progresso, 100)}%` }}
          >
            <div className="absolute inset-0 bg-white/20 animate-pulse"></div>
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-600">
          <p className="text-xs text-gray-400 flex items-center gap-1">
            <TrendingUp size={12} /> Portfolio Atual
          </p>
          <p className="text-lg font-bold text-green-400">{formatarMoeda(totalAtual)}</p>
        </div>
        <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-600">
          <p className="text-xs text-gray-400">Falta para R$ 1M</p>
          <p className="text-lg font-bold text-amber-400">{formatarMoeda(falta)}</p>
        </div>
      </div>

      {/* Projecao */}
      <div className="bg-slate-800/30 rounded-lg p-3 border border-dashed border-amber-500/30 mb-3">
        <p className="text-xs text-gray-400 mb-1">Projecao com aportes de R$ 2.000/mes + 1% a.m.</p>
        <p className="text-sm font-semibold text-amber-300">
          {mesesParaMeta < 600 ? (
            <>Voce atingira R$ 1M em aproximadamente <span className="text-amber-400">{anosParaMeta} anos e {mesesRestantes} meses</span></>
          ) : (
            <>Continue investindo! Cada aporte acelera sua jornada.</>
          )}
        </p>
      </div>

      {/* Frase motivacional */}
      <div className="flex items-start gap-2 bg-gradient-to-r from-amber-500/10 to-orange-500/10 rounded-lg p-3 border border-amber-500/20">
        <Sparkles size={16} className="text-amber-400 flex-shrink-0 mt-0.5" />
        <p className="text-sm text-amber-200 italic">
          "{frasesInvestimento[fraseIndex]}"
        </p>
      </div>
    </div>
  );
}

function Investimentos({ user, mes }) {
  const [investimentos, setInvestimentos] = useState(investimentosIniciais);
  const [showForm, setShowForm] = useState(false);
  const [novoInvestimento, setNovoInvestimento] = useState({
    tipo: 'ACAO',
    ticker: '',
    nome: '',
    valorInvestido: 0,
    cotas: 0,
    precoMedio: 0,
    precoAtual: 0,
    dividendoYield: 0,
    recomendacao: 'MANTER'
  });

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const totalInvestido = investimentos.reduce((acc, inv) => acc + inv.valorInvestido, 0);
  const totalAtual = investimentos.reduce((acc, inv) => acc + (inv.cotas * inv.precoAtual), 0);
  const lucroTotal = totalAtual - totalInvestido;
  const roiTotal = totalInvestido > 0 ? ((lucroTotal / totalInvestido) * 100).toFixed(2) : 0;

  const adicionarInvestimento = () => {
    if (novoInvestimento.ticker && novoInvestimento.valorInvestido > 0) {
      const precoMedio = novoInvestimento.cotas > 0
        ? novoInvestimento.valorInvestido / novoInvestimento.cotas
        : novoInvestimento.precoMedio;

      setInvestimentos([...investimentos, {
        ...novoInvestimento,
        id: Date.now(),
        precoMedio,
        precoAtual: novoInvestimento.precoAtual || precoMedio
      }]);
      setNovoInvestimento({
        tipo: 'ACAO',
        ticker: '',
        nome: '',
        valorInvestido: 0,
        cotas: 0,
        precoMedio: 0,
        precoAtual: 0,
        dividendoYield: 0,
        recomendacao: 'MANTER'
      });
      setShowForm(false);
    }
  };

  const removerInvestimento = (id) => {
    setInvestimentos(investimentos.filter(inv => inv.id !== id));
  };

  const atualizarCotacoes = () => {
    // Simulacao de atualizacao de cotacoes
    setInvestimentos(investimentos.map(inv => ({
      ...inv,
      precoAtual: inv.precoAtual * (0.98 + Math.random() * 0.04) // -2% a +2%
    })));
  };

  return (
    <div className="space-y-4">
      {/* Primeiro Milhao em Investimentos - focado apenas no portfolio */}
      <InvestmentMilestone totalAtual={totalAtual} totalInvestido={totalInvestido} />

      <div className="bg-slate-800/70 backdrop-blur-sm border border-slate-700 rounded-2xl p-4 shadow-xl">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <div className="p-1.5 bg-cyan-500/20 rounded-lg">
              <LineChart size={18} className="text-cyan-400" />
            </div>
            Investimentos
          </h2>
          <div className="flex gap-2">
            <button
              onClick={atualizarCotacoes}
              className="p-2 bg-slate-700 rounded-lg hover:bg-slate-600 transition-all"
            >
              <RefreshCw size={16} className="text-gray-400" />
            </button>
            <button
              onClick={() => setShowForm(!showForm)}
              className="p-2 bg-cyan-600 rounded-lg hover:bg-cyan-500 transition-all"
            >
              <Plus size={16} />
            </button>
          </div>
        </div>

        {/* Cards de Resumo */}
        <div className="grid grid-cols-3 gap-2 mb-4">
          <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600">
            <p className="text-xs text-gray-400">Investido</p>
            <p className="text-sm font-bold text-blue-400">{formatarMoeda(totalInvestido)}</p>
          </div>
          <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600">
            <p className="text-xs text-gray-400">Atual</p>
            <p className="text-sm font-bold text-green-400">{formatarMoeda(totalAtual)}</p>
          </div>
          <div className={`rounded-lg p-3 border ${lucroTotal >= 0 ? 'bg-green-900/30 border-green-700' : 'bg-red-900/30 border-red-700'}`}>
            <p className="text-xs text-gray-400">ROI</p>
            <p className={`text-sm font-bold ${lucroTotal >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {lucroTotal >= 0 ? '+' : ''}{roiTotal}%
            </p>
          </div>
        </div>

        {/* Dica da IA */}
        <div className="bg-gradient-to-r from-purple-900/30 to-blue-900/30 rounded-lg p-3 border border-purple-500/30 mb-4">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles size={16} className="text-purple-400" />
            <span className="text-sm font-semibold text-purple-300">Dica da IA</span>
          </div>
          <p className="text-xs text-gray-300">
            Com base no seu perfil, recomendo aumentar posicao em FIIs de logistica.
            O HGLG11 esta com dividend yield de 8.5% - acima da media do setor!
          </p>
        </div>

        {/* Form para novo investimento */}
        {showForm && (
          <div className="bg-slate-700/50 rounded-lg p-3 border border-slate-600 mb-4">
            <h3 className="font-semibold text-sm mb-2">Novo Investimento</h3>
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={novoInvestimento.tipo}
                  onChange={(e) => setNovoInvestimento({ ...novoInvestimento, tipo: e.target.value })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                >
                  {tiposInvestimento.map(t => <option key={t} value={t}>{t}</option>)}
                </select>
                <input
                  type="text"
                  placeholder="Ticker (ex: PETR4)"
                  value={novoInvestimento.ticker}
                  onChange={(e) => setNovoInvestimento({ ...novoInvestimento, ticker: e.target.value.toUpperCase() })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                />
              </div>
              <input
                type="text"
                placeholder="Nome do ativo"
                value={novoInvestimento.nome}
                onChange={(e) => setNovoInvestimento({ ...novoInvestimento, nome: e.target.value })}
                className="w-full bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="Valor investido"
                  value={novoInvestimento.valorInvestido || ''}
                  onChange={(e) => setNovoInvestimento({ ...novoInvestimento, valorInvestido: Number(e.target.value) })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                />
                <input
                  type="number"
                  placeholder="Quantidade cotas"
                  value={novoInvestimento.cotas || ''}
                  onChange={(e) => setNovoInvestimento({ ...novoInvestimento, cotas: Number(e.target.value) })}
                  className="bg-slate-600 border border-slate-500 rounded px-3 py-2 text-sm outline-none"
                />
              </div>
              <button
                onClick={adicionarInvestimento}
                className="w-full bg-cyan-600 hover:bg-cyan-500 rounded px-4 py-2 flex items-center justify-center gap-2 text-sm font-semibold"
              >
                <Plus size={14} /> Adicionar
              </button>
            </div>
          </div>
        )}

        {/* Lista de Ativos */}
        <div className="space-y-2">
          <h3 className="text-sm font-semibold text-gray-300 mb-2">Seus Ativos</h3>
          {investimentos.map(inv => {
            const valorAtual = inv.cotas * inv.precoAtual;
            const lucro = valorAtual - inv.valorInvestido;
            const roi = inv.valorInvestido > 0 ? ((lucro / inv.valorInvestido) * 100).toFixed(1) : 0;

            return (
              <div key={inv.id} className="bg-slate-700/50 rounded-lg p-3 border border-slate-600 hover:border-slate-500 transition-all">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm">{inv.ticker}</span>
                      <span className={`text-xs px-2 py-0.5 rounded ${
                        inv.recomendacao === 'COMPRAR' ? 'bg-green-500/20 text-green-400' :
                        inv.recomendacao === 'VENDER' ? 'bg-red-500/20 text-red-400' :
                        'bg-yellow-500/20 text-yellow-400'
                      }`}>
                        {inv.recomendacao}
                      </span>
                    </div>
                    <p className="text-xs text-gray-400">{inv.nome}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="text-right">
                      <p className="font-bold text-sm">{formatarMoeda(valorAtual)}</p>
                      <div className={`flex items-center justify-end gap-1 text-xs ${lucro >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                        {lucro >= 0 ? <ArrowUpRight size={12} /> : <ArrowDownRight size={12} />}
                        {lucro >= 0 ? '+' : ''}{roi}%
                      </div>
                    </div>
                    <button
                      onClick={() => removerInvestimento(inv.id)}
                      className="p-1 text-red-400 hover:text-red-300"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div>
                    <p className="text-gray-400">Cotas</p>
                    <p className="font-semibold">{inv.cotas}</p>
                  </div>
                  <div>
                    <p className="text-gray-400">PM</p>
                    <p className="font-semibold">{formatarMoeda(inv.precoMedio)}</p>
                  </div>
                  <div>
                    <p className="text-gray-400">DY</p>
                    <p className="font-semibold text-cyan-400">{inv.dividendoYield}%</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Info sobre API */}
        <div className="mt-4 p-3 bg-slate-700/30 rounded-lg border border-dashed border-slate-600">
          <p className="text-xs text-gray-400 text-center">
            Conecte sua API Claude para analises em tempo real e recomendacoes personalizadas
          </p>
        </div>
      </div>
    </div>
  );
}

export default Investimentos;
