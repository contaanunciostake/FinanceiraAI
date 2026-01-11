import React, { useState, useEffect } from 'react';
import { Home, Users, TrendingUp, Receipt, LineChart, BarChart3, Menu, X, DollarSign, LogOut, Sparkles } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import Dashboard from './components/Dashboard';
import Clientes from './components/Clientes';
import Receitas from './components/Receitas';
import Despesas from './components/Despesas';
import Investimentos from './components/Investimentos';
import Resumo from './components/Resumo';
import AudioWelcome from './components/AudioWelcome';
import Login from './components/Login';
import { useAuth } from './contexts/AuthContext';

// Componente de fundo animado com particulas
const AnimatedBackground = () => {
  return (
    <div className="fixed inset-0 overflow-hidden pointer-events-none z-0">
      {/* Gradiente base */}
      <div className="absolute inset-0 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950" />

      {/* Orbs flutuantes */}
      <motion.div
        className="absolute w-96 h-96 rounded-full bg-emerald-500/10 blur-3xl"
        animate={{
          x: [0, 100, 0],
          y: [0, -50, 0],
          scale: [1, 1.2, 1],
        }}
        transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
        style={{ top: '10%', left: '10%' }}
      />
      <motion.div
        className="absolute w-80 h-80 rounded-full bg-blue-500/10 blur-3xl"
        animate={{
          x: [0, -80, 0],
          y: [0, 80, 0],
          scale: [1, 0.8, 1],
        }}
        transition={{ duration: 25, repeat: Infinity, ease: "linear" }}
        style={{ top: '50%', right: '5%' }}
      />
      <motion.div
        className="absolute w-72 h-72 rounded-full bg-purple-500/10 blur-3xl"
        animate={{
          x: [0, 50, 0],
          y: [0, 100, 0],
          scale: [1, 1.3, 1],
        }}
        transition={{ duration: 30, repeat: Infinity, ease: "linear" }}
        style={{ bottom: '20%', left: '20%' }}
      />
    </div>
  );
};

// Navegacao Bottom Ultra Moderna
const MobileBottomNav = ({ menuItems, activeTab, setActiveTab }) => {
  return (
    <motion.nav
      className="lg:hidden fixed bottom-0 left-0 right-0 z-50"
      initial={{ y: 100 }}
      animate={{ y: 0 }}
      transition={{ type: "spring", damping: 20, stiffness: 300 }}
    >
      {/* Fundo com blur e gradiente */}
      <div className="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-900/98 to-slate-900/95 backdrop-blur-xl" />

      {/* Borda superior com brilho */}
      <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-emerald-500/50 to-transparent" />

      {/* Container dos botoes */}
      <div className="relative flex justify-around items-end px-2 pt-3 pb-6 safe-area-bottom">
        {menuItems.map(({ id, icon: Icon, label }, index) => {
          const isActive = activeTab === id;

          return (
            <motion.button
              key={id}
              onClick={() => setActiveTab(id)}
              className="relative flex flex-col items-center justify-center"
              whileTap={{ scale: 0.9 }}
            >
              {/* Container do icone */}
              <motion.div
                className={`relative flex items-center justify-center transition-all duration-300 ${
                  isActive
                    ? 'w-14 h-14 -mt-6 rounded-2xl bg-gradient-to-br from-emerald-400 via-emerald-500 to-teal-600 shadow-lg shadow-emerald-500/40'
                    : 'w-11 h-11 rounded-xl bg-slate-800/80'
                }`}
                animate={isActive ? {
                  scale: [1, 1.05, 1],
                } : {}}
                transition={{ duration: 2, repeat: Infinity }}
              >
                {/* Efeito de brilho no ativo */}
                {isActive && (
                  <>
                    <motion.div
                      className="absolute inset-0 rounded-2xl bg-gradient-to-br from-white/20 to-transparent"
                      animate={{ opacity: [0.5, 0.8, 0.5] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    />
                    <motion.div
                      className="absolute -inset-1 rounded-3xl bg-emerald-400/20 blur-md"
                      animate={{ opacity: [0.5, 1, 0.5], scale: [0.9, 1.1, 0.9] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    />
                  </>
                )}

                <Icon
                  size={isActive ? 24 : 20}
                  className={isActive ? 'text-white' : 'text-slate-400'}
                  strokeWidth={isActive ? 2.5 : 2}
                />
              </motion.div>

              {/* Label */}
              <motion.span
                className={`mt-1.5 text-[11px] font-semibold tracking-tight ${
                  isActive ? 'text-emerald-400' : 'text-slate-500'
                }`}
                animate={isActive ? { scale: [1, 1.05, 1] } : {}}
                transition={{ duration: 2, repeat: Infinity }}
              >
                {label.split(' ')[0]}
              </motion.span>

              {/* Indicador de ativo */}
              {isActive && (
                <motion.div
                  className="absolute -bottom-3 w-1 h-1 rounded-full bg-emerald-400"
                  layoutId="activeIndicator"
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring", stiffness: 500, damping: 30 }}
                />
              )}
            </motion.button>
          );
        })}
      </div>
    </motion.nav>
  );
};

// Header Mobile Minimalista
const MobileHeader = ({ primeiroNome, sidebarOpen, setSidebarOpen }) => {
  return (
    <motion.header
      className="lg:hidden fixed top-0 left-0 right-0 z-40 safe-area-top"
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      transition={{ type: "spring", damping: 20, stiffness: 300 }}
    >
      {/* Fundo com gradiente */}
      <div className="absolute inset-0 bg-gradient-to-b from-slate-950 via-slate-900/98 to-transparent" />

      <div className="relative flex items-center justify-between px-4 py-3">
        {/* Logo */}
        <motion.div
          className="flex items-center gap-2.5"
          whileTap={{ scale: 0.95 }}
        >
          <div className="relative">
            <div className="p-2 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-xl shadow-lg shadow-emerald-500/30">
              <DollarSign size={20} className="text-white" />
            </div>
            <motion.div
              className="absolute -inset-1 rounded-xl bg-emerald-400/20 blur-sm -z-10"
              animate={{ opacity: [0.5, 1, 0.5], scale: [0.9, 1.1, 0.9] }}
              transition={{ duration: 3, repeat: Infinity }}
            />
          </div>
          <div>
            <h1 className="font-bold text-lg text-white tracking-tight">FinanceiraAI</h1>
            <p className="text-[10px] text-emerald-400/80 -mt-0.5">Ola, {primeiroNome}</p>
          </div>
        </motion.div>

        {/* Menu Button */}
        <motion.button
          onClick={() => setSidebarOpen(!sidebarOpen)}
          className="p-2.5 rounded-xl bg-slate-800/80 border border-slate-700/50"
          whileTap={{ scale: 0.9 }}
          whileHover={{ scale: 1.05 }}
        >
          <AnimatePresence mode="wait">
            {sidebarOpen ? (
              <motion.div
                key="close"
                initial={{ rotate: -90, opacity: 0 }}
                animate={{ rotate: 0, opacity: 1 }}
                exit={{ rotate: 90, opacity: 0 }}
              >
                <X size={20} className="text-slate-300" />
              </motion.div>
            ) : (
              <motion.div
                key="menu"
                initial={{ rotate: 90, opacity: 0 }}
                animate={{ rotate: 0, opacity: 1 }}
                exit={{ rotate: -90, opacity: 0 }}
              >
                <Menu size={20} className="text-slate-300" />
              </motion.div>
            )}
          </AnimatePresence>
        </motion.button>
      </div>
    </motion.header>
  );
};

function App() {
  const { user, loading, isAuthenticated, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('home');
  const [mes, setMes] = useState(new Date().getMonth());
  const [ano, setAno] = useState(2026);
  const [mostrarMetas, setMostrarMetas] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [scrollY, setScrollY] = useState(0);

  // Detectar scroll para efeitos
  useEffect(() => {
    const handleScroll = () => setScrollY(window.scrollY);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // Loading Screen Animado
  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 flex items-center justify-center">
        <motion.div
          className="text-center"
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <motion.div
            className="relative p-5 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-3xl inline-block mb-4 shadow-2xl shadow-emerald-500/30"
            animate={{
              rotate: [0, 5, -5, 0],
              scale: [1, 1.05, 1]
            }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            <DollarSign size={48} className="text-white" />
            <motion.div
              className="absolute -inset-2 rounded-3xl bg-emerald-400/30 blur-xl -z-10"
              animate={{ opacity: [0.5, 1, 0.5], scale: [0.8, 1.2, 0.8] }}
              transition={{ duration: 2, repeat: Infinity }}
            />
          </motion.div>
          <motion.p
            className="text-slate-400 font-medium"
            animate={{ opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 1.5, repeat: Infinity }}
          >
            Carregando...
          </motion.p>
        </motion.div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Login />;
  }

  const menuItems = [
    { id: 'home', icon: Home, label: 'Dashboard' },
    { id: 'clientes', icon: Users, label: 'Clientes' },
    { id: 'receitas', icon: TrendingUp, label: 'Receitas' },
    { id: 'despesas', icon: Receipt, label: 'Despesas' },
    { id: 'investimentos', icon: LineChart, label: 'Investir' },
    { id: 'resumo', icon: BarChart3, label: 'Resumo' },
  ];

  const sharedProps = {
    mes,
    setMes,
    ano,
    setAno,
    mostrarMetas,
    setMostrarMetas,
    user,
  };

  const renderTela = () => {
    const screens = {
      home: Dashboard,
      clientes: Clientes,
      receitas: Receitas,
      despesas: Despesas,
      investimentos: Investimentos,
      resumo: Resumo,
    };
    const Screen = screens[activeTab] || Dashboard;
    return <Screen {...sharedProps} />;
  };

  const handleMenuClick = (id) => {
    setActiveTab(id);
    setSidebarOpen(false);
  };

  const primeiroNome = user?.nome?.split(' ')[0] || 'Usuario';

  return (
    <div className="min-h-screen text-white overflow-x-hidden">
      {/* Fundo Animado */}
      <AnimatedBackground />

      {/* Audio Welcome */}
      <AudioWelcome />

      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 bg-slate-900/95 border-r border-slate-700/50 backdrop-blur-xl z-40">
        <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-700/50">
          <div className="p-2.5 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-xl shadow-lg shadow-emerald-500/30">
            <DollarSign size={28} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">FinanceiraAI</h1>
            <p className="text-xs text-emerald-400/80">Gestao Financeira</p>
          </div>
        </div>

        <nav className="flex-1 px-4 py-6 space-y-2">
          {menuItems.map(({ id, icon: Icon, label }) => (
            <motion.button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${
                activeTab === id
                  ? 'bg-gradient-to-r from-emerald-500 to-teal-600 text-white shadow-lg shadow-emerald-500/30'
                  : 'text-slate-400 hover:bg-slate-800/50 hover:text-white'
              }`}
              whileHover={{ x: 4 }}
              whileTap={{ scale: 0.98 }}
            >
              <Icon size={20} />
              <span className="font-medium">{label}</span>
            </motion.button>
          ))}
        </nav>

        <div className="px-4 py-4 border-t border-slate-700/50">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-full flex items-center justify-center shadow-lg shadow-emerald-500/30">
              <span className="text-white font-bold">{primeiroNome[0]}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">{user?.nome}</p>
              <p className="text-xs text-slate-500 truncate">{user?.email}</p>
            </div>
          </div>
          <motion.button
            onClick={logout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 bg-slate-800/80 hover:bg-red-500/20 hover:text-red-400 rounded-xl text-sm text-slate-400 transition-all border border-slate-700/50"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            <LogOut size={16} />
            Sair
          </motion.button>
        </div>
      </aside>

      {/* Mobile Header */}
      <MobileHeader
        primeiroNome={primeiroNome}
        sidebarOpen={sidebarOpen}
        setSidebarOpen={setSidebarOpen}
      />

      {/* Mobile Sidebar Overlay */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            className="lg:hidden fixed inset-0 z-50"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <motion.div
              className="absolute inset-0 bg-black/70 backdrop-blur-sm"
              onClick={() => setSidebarOpen(false)}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            />
            <motion.aside
              className="absolute left-0 top-0 bottom-0 w-72 bg-slate-900/98 backdrop-blur-xl border-r border-slate-700/50 p-4 flex flex-col"
              initial={{ x: -300 }}
              animate={{ x: 0 }}
              exit={{ x: -300 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
            >
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-2">
                  <div className="p-2 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-xl shadow-lg shadow-emerald-500/30">
                    <DollarSign size={24} className="text-white" />
                  </div>
                  <span className="font-bold text-xl">FinanceiraAI</span>
                </div>
                <motion.button
                  onClick={() => setSidebarOpen(false)}
                  className="p-2 rounded-xl bg-slate-800/80"
                  whileTap={{ scale: 0.9 }}
                >
                  <X size={20} />
                </motion.button>
              </div>

              <div className="flex items-center gap-3 mb-6 p-3 bg-slate-800/50 rounded-xl border border-slate-700/50">
                <div className="w-10 h-10 bg-gradient-to-br from-emerald-400 to-teal-600 rounded-full flex items-center justify-center shadow-lg shadow-emerald-500/30">
                  <span className="text-white font-bold">{primeiroNome[0]}</span>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white truncate">{user?.nome}</p>
                  <p className="text-xs text-slate-500 truncate">{user?.email}</p>
                </div>
              </div>

              <nav className="space-y-2 flex-1">
                {menuItems.map(({ id, icon: Icon, label }, index) => (
                  <motion.button
                    key={id}
                    onClick={() => handleMenuClick(id)}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
                      activeTab === id
                        ? 'bg-gradient-to-r from-emerald-500 to-teal-600 text-white shadow-lg shadow-emerald-500/30'
                        : 'text-slate-400 hover:bg-slate-800/50'
                    }`}
                    initial={{ x: -50, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ delay: index * 0.05 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <Icon size={20} />
                    <span>{label}</span>
                  </motion.button>
                ))}
              </nav>

              <motion.button
                onClick={logout}
                className="flex items-center justify-center gap-2 px-4 py-3 bg-slate-800/80 hover:bg-red-500/20 hover:text-red-400 rounded-xl text-slate-400 transition-all mt-4 border border-slate-700/50"
                whileTap={{ scale: 0.98 }}
              >
                <LogOut size={18} />
                Sair da conta
              </motion.button>
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <main className="lg:pl-64 relative z-10">
        {/* Desktop Header */}
        <header className="hidden lg:flex items-center justify-between px-8 py-4 border-b border-slate-700/30 bg-slate-900/30 backdrop-blur-sm sticky top-0 z-30">
          <div>
            <h2 className="text-2xl font-bold">{menuItems.find(m => m.id === activeTab)?.label}</h2>
            <p className="text-sm text-slate-400">Bem-vindo, {primeiroNome}</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 bg-slate-800/80 rounded-xl px-4 py-2 border border-slate-700/50">
              <span className="text-sm text-slate-400">Metas:</span>
              <motion.button
                onClick={() => setMostrarMetas(!mostrarMetas)}
                className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${
                  mostrarMetas
                    ? 'bg-gradient-to-r from-emerald-500 to-teal-600 text-white shadow-lg shadow-emerald-500/30'
                    : 'bg-slate-700 text-slate-400'
                }`}
                whileTap={{ scale: 0.95 }}
              >
                {mostrarMetas ? 'ON' : 'OFF'}
              </motion.button>
            </div>
          </div>
        </header>

        {/* Content Area */}
        <div className="pt-20 pb-28 lg:pt-0 lg:pb-8">
          <div className="p-4 lg:p-8 max-w-lg mx-auto lg:max-w-none">
            <div className="lg:grid lg:grid-cols-12 lg:gap-8">
              <div className="lg:col-span-8">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeTab}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -20 }}
                    transition={{ duration: 0.2 }}
                  >
                    {renderTela()}
                  </motion.div>
                </AnimatePresence>
              </div>

              {/* Desktop Sidebar */}
              <div className="hidden lg:block lg:col-span-4 space-y-6">
                <motion.div
                  className="bg-slate-800/50 backdrop-blur-sm border border-slate-700/50 rounded-2xl p-6"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.1 }}
                >
                  <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                    <Sparkles size={18} className="text-emerald-400" />
                    Resumo Rapido
                  </h3>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center p-3 bg-slate-700/30 rounded-xl">
                      <span className="text-slate-400">Clientes Ativos</span>
                      <span className="text-xl font-bold text-blue-400">2</span>
                    </div>
                    <div className="flex justify-between items-center p-3 bg-slate-700/30 rounded-xl">
                      <span className="text-slate-400">Meta Clientes</span>
                      <span className="text-xl font-bold text-emerald-400">9</span>
                    </div>
                    <div className="flex justify-between items-center p-3 bg-slate-700/30 rounded-xl">
                      <span className="text-slate-400">Metas Ativas</span>
                      <span className={`text-xl font-bold ${mostrarMetas ? 'text-emerald-400' : 'text-slate-500'}`}>
                        {mostrarMetas ? 'Sim' : 'Nao'}
                      </span>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  className="bg-slate-800/50 backdrop-blur-sm border border-slate-700/50 rounded-2xl p-6"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.2 }}
                >
                  <h3 className="text-lg font-bold mb-4">Periodo</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="text-sm text-slate-400 block mb-1">Mes</label>
                      <select
                        value={mes}
                        onChange={(e) => setMes(Number(e.target.value))}
                        className="w-full bg-slate-700/50 border border-slate-600/50 rounded-xl px-4 py-2.5 text-white focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/50 transition-all"
                      >
                        {['Janeiro', 'Fevereiro', 'Marco', 'Abril', 'Maio', 'Junho',
                          'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'].map((m, i) => (
                          <option key={i} value={i}>{m}</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="text-sm text-slate-400 block mb-1">Ano</label>
                      <select
                        value={ano}
                        onChange={(e) => setAno(Number(e.target.value))}
                        className="w-full bg-slate-700/50 border border-slate-600/50 rounded-xl px-4 py-2.5 text-white focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/50 transition-all"
                      >
                        {[2025, 2026, 2027, 2028].map(a => (
                          <option key={a} value={a}>{a}</option>
                        ))}
                      </select>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  className="bg-slate-800/50 backdrop-blur-sm border border-slate-700/50 rounded-2xl p-6"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.3 }}
                >
                  <h3 className="text-lg font-bold mb-4">Acoes Rapidas</h3>
                  <div className="space-y-2">
                    <motion.button
                      onClick={() => setActiveTab('receitas')}
                      className="w-full py-2.5 px-4 bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-400 hover:to-emerald-500 rounded-xl text-sm font-medium transition-all shadow-lg shadow-green-500/20"
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      + Nova Receita
                    </motion.button>
                    <motion.button
                      onClick={() => setActiveTab('despesas')}
                      className="w-full py-2.5 px-4 bg-gradient-to-r from-red-500 to-rose-600 hover:from-red-400 hover:to-rose-500 rounded-xl text-sm font-medium transition-all shadow-lg shadow-red-500/20"
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      + Nova Despesa
                    </motion.button>
                    <motion.button
                      onClick={() => setActiveTab('investimentos')}
                      className="w-full py-2.5 px-4 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 rounded-xl text-sm font-medium transition-all shadow-lg shadow-cyan-500/20"
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      + Novo Investimento
                    </motion.button>
                  </div>
                </motion.div>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Mobile Bottom Navigation */}
      <MobileBottomNav
        menuItems={menuItems}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />
    </div>
  );
}

export default App;
