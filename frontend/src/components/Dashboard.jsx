import React, { useState, useEffect, useRef } from 'react';
import { DollarSign, TrendingUp, Calendar, Target, Wallet, Sparkles, ChevronUp, ChevronDown, Zap } from 'lucide-react';
import { motion, useInView, useSpring, useTransform } from 'framer-motion';
import MotivationalBanner from './MotivationalBanner';

const meses = ['Janeiro', 'Fevereiro', 'Marco', 'Abril', 'Maio', 'Junho',
               'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];

// Dados base do sistema original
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
  { id: 10, descricao: 'Cliente 5 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 11, descricao: 'Cliente 5 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 12, descricao: 'Cliente 6 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 13, descricao: 'Cliente 6 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 14, descricao: 'Cliente 7 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 15, descricao: 'Cliente 7 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 16, descricao: 'Cliente 8 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 17, descricao: 'Cliente 8 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false }
];

const despesasIniciais = [
  { id: 2, categoria: 'Transporte', descricao: 'Combustivel', valor: 800, tipo: 'variavel', ativo: true },
  { id: 3, categoria: 'Moradia', descricao: 'Aluguel', valor: 600, tipo: 'fixa', ativo: true },
  { id: 4, categoria: 'Alimentacao', descricao: 'Supermercado', valor: 1200, tipo: 'variavel', ativo: true },
  { id: 5, categoria: 'Lazer', descricao: 'Saidas com a Mulher', valor: 800, tipo: 'variavel', ativo: true },
  { id: 6, categoria: 'Poupanca', descricao: 'Estetica', valor: 1500, tipo: 'investimento', ativo: true }
];

// Componente de numero animado
const AnimatedNumber = ({ value, prefix = '', suffix = '' }) => {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    const duration = 1500;
    const startTime = Date.now();
    const startValue = displayValue;

    const animate = () => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);

      // Easing function
      const easeOut = 1 - Math.pow(1 - progress, 3);
      const current = startValue + (value - startValue) * easeOut;

      setDisplayValue(current);

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
  }, [value]);

  return (
    <span>
      {prefix}
      {new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(displayValue)}
      {suffix}
    </span>
  );
};

// Card animado com efeito de brilho
const GlowingCard = ({ children, color = 'emerald', delay = 0, className = '' }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: '-50px' });

  const colorClasses = {
    emerald: {
      gradient: 'from-emerald-900/60 to-cyan-900/60',
      border: 'border-emerald-500/50',
      glow: 'bg-emerald-500/20',
      shadow: 'shadow-emerald-500/20'
    },
    blue: {
      gradient: 'from-blue-900/60 to-indigo-900/60',
      border: 'border-blue-500/50',
      glow: 'bg-blue-500/20',
      shadow: 'shadow-blue-500/20'
    },
    green: {
      gradient: 'from-green-900/60 to-emerald-900/60',
      border: 'border-green-500/50',
      glow: 'bg-green-500/20',
      shadow: 'shadow-green-500/20'
    },
    orange: {
      gradient: 'from-orange-900/60 to-red-900/60',
      border: 'border-orange-500/50',
      glow: 'bg-orange-500/20',
      shadow: 'shadow-orange-500/20'
    },
    purple: {
      gradient: 'from-purple-900/60 to-pink-900/60',
      border: 'border-purple-500/50',
      glow: 'bg-purple-500/20',
      shadow: 'shadow-purple-500/20'
    }
  };

  const colors = colorClasses[color] || colorClasses.emerald;

  return (
    <motion.div
      ref={ref}
      className={`relative overflow-hidden bg-gradient-to-br ${colors.gradient} backdrop-blur-sm border-2 ${colors.border} rounded-2xl p-5 shadow-xl ${colors.shadow} ${className}`}
      initial={{ opacity: 0, y: 30, scale: 0.95 }}
      animate={isInView ? { opacity: 1, y: 0, scale: 1 } : {}}
      transition={{ duration: 0.5, delay: delay * 0.1, ease: 'easeOut' }}
      whileHover={{ scale: 1.02, y: -2 }}
      whileTap={{ scale: 0.98 }}
    >
      {/* Efeito de brilho animado */}
      <motion.div
        className={`absolute -inset-1 ${colors.glow} blur-xl opacity-0`}
        animate={{ opacity: [0, 0.5, 0] }}
        transition={{ duration: 3, repeat: Infinity, delay: delay * 0.2 }}
      />

      {/* Linha de brilho que passa */}
      <motion.div
        className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent -skew-x-12"
        initial={{ x: '-100%' }}
        animate={{ x: '200%' }}
        transition={{ duration: 3, repeat: Infinity, repeatDelay: 2, ease: 'easeInOut' }}
      />

      <div className="relative z-10">
        {children}
      </div>
    </motion.div>
  );
};

// Mini grafico de barras animado
const MiniBarChart = ({ data, color = 'emerald' }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  const maxValue = Math.max(...data);

  const colorClasses = {
    emerald: 'from-emerald-400 to-teal-500',
    blue: 'from-blue-400 to-indigo-500',
    green: 'from-green-400 to-emerald-500',
    purple: 'from-purple-400 to-pink-500'
  };

  return (
    <div ref={ref} className="flex items-end gap-1 h-16">
      {data.map((value, index) => (
        <motion.div
          key={index}
          className={`flex-1 bg-gradient-to-t ${colorClasses[color]} rounded-t-sm opacity-80`}
          initial={{ height: 0 }}
          animate={isInView ? { height: `${(value / maxValue) * 100}%` } : {}}
          transition={{ duration: 0.5, delay: index * 0.05, ease: 'easeOut' }}
        />
      ))}
    </div>
  );
};

// Grafico de progresso circular animado
const CircularProgress = ({ value, max, color = 'emerald', size = 80, strokeWidth = 8 }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  const percentage = (value / max) * 100;
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;

  const colorClasses = {
    emerald: { stroke: '#10b981', text: 'text-emerald-400' },
    blue: { stroke: '#3b82f6', text: 'text-blue-400' },
    green: { stroke: '#22c55e', text: 'text-green-400' },
    purple: { stroke: '#a855f7', text: 'text-purple-400' }
  };

  const colors = colorClasses[color];

  return (
    <div ref={ref} className="relative" style={{ width: size, height: size }}>
      <svg className="transform -rotate-90" width={size} height={size}>
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          stroke="rgba(255,255,255,0.1)"
          fill="none"
        />
        {/* Progress circle */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          stroke={colors.stroke}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={isInView ? { strokeDashoffset: circumference - (percentage / 100) * circumference } : {}}
          transition={{ duration: 1.5, ease: 'easeOut' }}
        />
      </svg>
      <div className={`absolute inset-0 flex items-center justify-center ${colors.text} font-bold text-sm`}>
        {value}/{max}
      </div>
    </div>
  );
};

// Indicador de tendencia animado
const TrendIndicator = ({ value, previousValue }) => {
  const change = value - previousValue;
  const percentChange = previousValue > 0 ? ((change / previousValue) * 100).toFixed(1) : 0;
  const isPositive = change >= 0;

  return (
    <motion.div
      className={`flex items-center gap-1 text-xs font-medium ${isPositive ? 'text-green-400' : 'text-red-400'}`}
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.5 }}
    >
      <motion.div
        animate={{ y: isPositive ? [0, -2, 0] : [0, 2, 0] }}
        transition={{ duration: 1, repeat: Infinity }}
      >
        {isPositive ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
      </motion.div>
      <span>{Math.abs(percentChange)}%</span>
    </motion.div>
  );
};

function Dashboard({ mes, setMes, ano, setAno, mostrarMetas, setMostrarMetas, user }) {
  const [despesas] = useState(despesasIniciais);

  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const getReceitasAtivas = () => {
    return [...receitasBase, ...(mostrarMetas ? receitasMetas : [])];
  };

  const calcularReceitaEmpresaMes = () => {
    let totalBruto = 0;
    let totalImpostos = 0;
    const receitas = getReceitasAtivas();

    receitas.forEach(receita => {
      const dataInicio = new Date(receita.dataInicio);
      let valorMes = 0;

      if (receita.tipo === 'unica') {
        if (dataInicio.getMonth() === mes && dataInicio.getFullYear() === ano) {
          valorMes = receita.valorBruto;
        }
      } else if (receita.tipo === 'mensal') {
        const mesesDesdeInicio = (ano - dataInicio.getFullYear()) * 12 + (mes - dataInicio.getMonth());
        if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
          valorMes = receita.valorBruto;
        }
      }

      totalBruto += valorMes;
      totalImpostos += valorMes * receita.imposto;
    });

    return { bruto: totalBruto, impostos: totalImpostos, liquido: totalBruto - totalImpostos };
  };

  const calcularLiquidezAnual = () => {
    let totalBrutoAno = 0;
    let totalImpostosAno = 0;
    const receitas = getReceitasAtivas();

    for (let m = 0; m < 12; m++) {
      receitas.forEach(receita => {
        const dataInicio = new Date(receita.dataInicio);
        let valorMes = 0;

        if (receita.tipo === 'unica') {
          if (dataInicio.getMonth() === m && dataInicio.getFullYear() === ano) {
            valorMes = receita.valorBruto;
          }
        } else if (receita.tipo === 'mensal') {
          const mesesDesdeInicio = (ano - dataInicio.getFullYear()) * 12 + (m - dataInicio.getMonth());
          if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
            valorMes = receita.valorBruto;
          }
        }

        totalBrutoAno += valorMes;
        totalImpostosAno += valorMes * receita.imposto;
      });
    }

    const liquidoAno = totalBrutoAno - totalImpostosAno;
    return {
      bruto: totalBrutoAno,
      impostos: totalImpostosAno,
      liquido: liquidoAno,
      empresaReserva: liquidoAno * 0.20,
      socio: liquidoAno * 0.40
    };
  };

  const calcularParteSocio = () => calcularReceitaEmpresaMes().liquido * 0.25;
  const calcularDespesaMes = () => despesas.filter(d => d.ativo).reduce((acc, desp) => acc + desp.valor, 0);
  const calcularSaldoPessoal = () => calcularParteSocio() - calcularDespesaMes();

  const receitaEmpresa = calcularReceitaEmpresaMes();
  const minhaReceita = calcularParteSocio();
  const minhasDespesas = calcularDespesaMes();
  const meuSaldo = calcularSaldoPessoal();
  const liquidezAnual = calcularLiquidezAnual();

  // Dados para o calculo do milhao
  const todasReceitas = getReceitasAtivas();
  const liquidezAnualData = {
    receitas: todasReceitas.map(r => ({
      ...r,
      imposto: r.imposto || 0.05
    }))
  };

  // Calcular saldo acumulado ate o mes atual
  const calcularSaldoAcumulado = () => {
    let acumulado = 0;
    const receitas = getReceitasAtivas();

    for (let m = 0; m <= mes; m++) {
      let liquidoMes = 0;

      receitas.forEach(receita => {
        const dataInicio = new Date(receita.dataInicio);
        let valorMes = 0;

        if (receita.tipo === 'unica') {
          if (dataInicio.getMonth() === m && dataInicio.getFullYear() === ano) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        } else if (receita.tipo === 'mensal') {
          const mesesDesdeInicio = (ano - dataInicio.getFullYear()) * 12 + (m - dataInicio.getMonth());
          if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        }

        liquidoMes += valorMes;
      });

      // 25% para o socio por mes
      acumulado += liquidoMes * 0.25;
    }

    return acumulado;
  };

  // Gerar dados para grafico de barras (ultimos 6 meses)
  const gerarDadosGrafico = () => {
    const dados = [];
    const receitas = getReceitasAtivas();

    for (let i = 5; i >= 0; i--) {
      let mesCalc = mes - i;
      let anoCalc = ano;
      if (mesCalc < 0) {
        mesCalc += 12;
        anoCalc -= 1;
      }

      let liquidoMes = 0;
      receitas.forEach(receita => {
        const dataInicio = new Date(receita.dataInicio);
        let valorMes = 0;

        if (receita.tipo === 'unica') {
          if (dataInicio.getMonth() === mesCalc && dataInicio.getFullYear() === anoCalc) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        } else if (receita.tipo === 'mensal') {
          const mesesDesdeInicio = (anoCalc - dataInicio.getFullYear()) * 12 + (mesCalc - dataInicio.getMonth());
          if (mesesDesdeInicio >= 0 && (!receita.meses || mesesDesdeInicio < receita.meses)) {
            valorMes = receita.valorBruto * (1 - receita.imposto);
          }
        }

        liquidoMes += valorMes;
      });

      dados.push(liquidoMes * 0.25);
    }

    return dados;
  };

  const saldoAcumulado = calcularSaldoAcumulado();
  const primeiroNome = user?.nome?.split(' ')[0] || 'Usuario';
  const dadosGrafico = gerarDadosGrafico();
  const receitaMesAnterior = dadosGrafico[dadosGrafico.length - 2] || 0;

  return (
    <div className="space-y-4">
      <MotivationalBanner
        user={user}
        mesAtual={mes}
        liquidezAnualData={liquidezAnualData}
      />

      {/* Card Saldo Total - Principal */}
      <GlowingCard color="emerald" delay={0}>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <motion.div
              className="p-3 bg-emerald-500/30 rounded-xl"
              animate={{
                boxShadow: ['0 0 0 0 rgba(16, 185, 129, 0)', '0 0 20px 5px rgba(16, 185, 129, 0.3)', '0 0 0 0 rgba(16, 185, 129, 0)']
              }}
              transition={{ duration: 2, repeat: Infinity }}
            >
              <Wallet size={28} className="text-emerald-400" />
            </motion.div>
            <div>
              <p className="text-xs text-emerald-300 uppercase tracking-wider font-medium">Saldo Total</p>
              <p className="text-lg font-bold text-white">{primeiroNome}</p>
            </div>
          </div>
          <div className="text-right">
            <TrendIndicator value={minhaReceita} previousValue={receitaMesAnterior} />
            <p className="text-xs text-gray-400">ate {meses[mes]}/{ano}</p>
          </div>
        </div>

        <motion.p
          className="text-4xl font-bold text-emerald-400 mt-2"
          initial={{ opacity: 0, scale: 0.5 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, type: 'spring' }}
        >
          <AnimatedNumber value={saldoAcumulado} />
        </motion.p>

        <div className="flex items-center justify-between mt-3">
          <p className="text-xs text-gray-400">Acumulado de Jan a {meses[mes]}</p>
          <motion.div
            className="flex items-center gap-1 text-emerald-400"
            animate={{ opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            <Sparkles size={12} />
            <span className="text-xs font-medium">{mes + 1} meses</span>
          </motion.div>
        </div>

        {/* Mini grafico */}
        <div className="mt-4 pt-4 border-t border-emerald-500/20">
          <p className="text-xs text-gray-400 mb-2">Ultimos 6 meses</p>
          <MiniBarChart data={dadosGrafico} color="emerald" />
        </div>
      </GlowingCard>

      {/* Header com seletores */}
      <GlowingCard color="blue" delay={1} className="p-4">
        <div className="flex gap-2 items-center flex-wrap">
          <motion.div
            animate={{ rotate: [0, 360] }}
            transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
          >
            <Calendar size={18} className="text-blue-400" />
          </motion.div>
          <select
            value={mes}
            onChange={(e) => setMes(Number(e.target.value))}
            className="bg-slate-700/80 rounded-xl px-4 py-2.5 text-sm text-white border border-slate-600/50 outline-none focus:border-blue-500 transition-all"
          >
            {meses.map((m, i) => <option key={i} value={i}>{m}</option>)}
          </select>
          <select
            value={ano}
            onChange={(e) => setAno(Number(e.target.value))}
            className="bg-slate-700/80 rounded-xl px-4 py-2.5 text-sm text-white border border-slate-600/50 outline-none focus:border-blue-500 transition-all"
          >
            {[2025, 2026, 2027].map(a => <option key={a} value={a}>{a}</option>)}
          </select>
        </div>
      </GlowingCard>

      {/* Metas com progresso circular */}
      <GlowingCard color="green" delay={2}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-bold flex items-center gap-2">
            <motion.div
              className="p-2 bg-green-500/20 rounded-xl"
              animate={{ scale: [1, 1.1, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            >
              <Target size={18} className="text-green-400" />
            </motion.div>
            <span>Metas de Clientes</span>
          </h2>
          <motion.button
            onClick={() => setMostrarMetas(!mostrarMetas)}
            className={`px-5 py-2.5 rounded-xl text-sm font-bold border-2 transition-all ${
              mostrarMetas
                ? 'bg-gradient-to-r from-green-500 to-emerald-600 border-green-400 shadow-lg shadow-green-500/30'
                : 'bg-slate-700/80 border-slate-600'
            }`}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            {mostrarMetas ? 'ON' : 'OFF'}
          </motion.button>
        </div>

        <p className="text-sm text-gray-300 mb-4">
          {mostrarMetas ? '7 novos clientes (R$ 40k impl. + R$ 3.056/mes)' : 'Apenas receitas confirmadas'}
        </p>

        <div className="flex items-center justify-around">
          <div className="text-center">
            <CircularProgress value={2} max={9} color="blue" size={90} />
            <p className="text-xs text-gray-400 mt-2">Atual</p>
          </div>
          <motion.div
            className="flex items-center gap-2"
            animate={{ x: [0, 10, 0] }}
            transition={{ duration: 1.5, repeat: Infinity }}
          >
            <Zap size={20} className="text-yellow-400" />
          </motion.div>
          <div className="text-center">
            <CircularProgress value={9} max={9} color="green" size={90} />
            <p className="text-xs text-gray-400 mt-2">Meta</p>
          </div>
        </div>
      </GlowingCard>

      {/* Cards Principais - Receita e Saldo */}
      <div className="grid grid-cols-2 gap-3">
        <GlowingCard color="green" delay={3} className="p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-green-300 font-medium">Receita Mensal</span>
            <motion.div
              animate={{ y: [0, -3, 0] }}
              transition={{ duration: 1, repeat: Infinity }}
            >
              <TrendingUp size={16} className="text-green-400" />
            </motion.div>
          </div>
          <motion.p
            className="text-xl font-bold text-green-400"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
          >
            <AnimatedNumber value={minhaReceita} />
          </motion.p>
        </GlowingCard>

        <GlowingCard
          color={meuSaldo >= 0 ? 'blue' : 'orange'}
          delay={4}
          className="p-4"
        >
          <div className="flex items-center justify-between mb-2">
            <span className={`text-xs font-medium ${meuSaldo >= 0 ? 'text-blue-300' : 'text-orange-300'}`}>
              Saldo
            </span>
            <motion.div
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 1, repeat: Infinity }}
            >
              <DollarSign size={16} className={meuSaldo >= 0 ? 'text-blue-400' : 'text-orange-400'} />
            </motion.div>
          </div>
          <motion.p
            className={`text-xl font-bold ${meuSaldo >= 0 ? 'text-blue-400' : 'text-orange-400'}`}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
          >
            <AnimatedNumber value={meuSaldo} />
          </motion.p>
        </GlowingCard>
      </div>

      {/* Card de Despesas Rapido */}
      <GlowingCard color="purple" delay={5}>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-bold text-purple-300">Despesas do Mes</h3>
          <motion.span
            className="text-lg font-bold text-purple-400"
            animate={{ opacity: [0.7, 1, 0.7] }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            {formatarMoeda(minhasDespesas)}
          </motion.span>
        </div>

        <div className="space-y-2">
          {despesas.filter(d => d.ativo).slice(0, 3).map((desp, index) => (
            <motion.div
              key={desp.id}
              className="flex items-center justify-between text-sm"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.5 + index * 0.1 }}
            >
              <span className="text-gray-400">{desp.descricao}</span>
              <span className="text-purple-300">{formatarMoeda(desp.valor)}</span>
            </motion.div>
          ))}
          {despesas.filter(d => d.ativo).length > 3 && (
            <p className="text-xs text-gray-500 text-center pt-1">
              +{despesas.filter(d => d.ativo).length - 3} mais...
            </p>
          )}
        </div>
      </GlowingCard>
    </div>
  );
}

export default Dashboard;
