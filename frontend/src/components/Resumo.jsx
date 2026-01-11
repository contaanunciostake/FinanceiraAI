import React from 'react';
import { BarChart3 } from 'lucide-react';
import MotivationalBanner from './MotivationalBanner';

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
  { id: 10, descricao: 'Cliente 5 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 11, descricao: 'Cliente 5 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 12, descricao: 'Cliente 6 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 13, descricao: 'Cliente 6 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 14, descricao: 'Cliente 7 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 15, descricao: 'Cliente 7 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false },
  { id: 16, descricao: 'Cliente 8 - Implementacao', valorBruto: 40000, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'unica', base: false },
  { id: 17, descricao: 'Cliente 8 - Mensalidade', valorBruto: 3056, imposto: 0.05, dataInicio: '2026-01-05', tipo: 'mensal', meses: 12, base: false }
];

function Resumo({ ano, user, mostrarMetas }) {
  const primeiroNome = user?.nome?.split(' ')[0] || 'Usuario';
  const formatarMoeda = (valor) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
  };

  const getReceitasAtivas = () => {
    return [...receitasBase, ...(mostrarMetas ? receitasMetas : [])];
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

  const calcularPorMes = () => {
    const receitas = getReceitasAtivas();
    const porMes = [];

    for (let m = 0; m < 12; m++) {
      let bruto = 0;
      let impostos = 0;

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

        bruto += valorMes;
        impostos += valorMes * receita.imposto;
      });

      porMes.push({
        mes: meses[m],
        bruto,
        liquido: bruto - impostos
      });
    }

    return porMes;
  };

  const liquidezAnual = calcularLiquidezAnual();
  const dadosMes = calcularPorMes();

  // Dados para o MotivationalBanner
  const liquidezAnualData = {
    receitas: getReceitasAtivas().map(r => ({
      ...r,
      imposto: r.imposto || 0.05
    }))
  };

  return (
    <div className="space-y-4">
      <MotivationalBanner user={user} mesAtual={11} liquidezAnualData={liquidezAnualData} />

      <div className="bg-slate-800/70 backdrop-blur-sm border border-slate-700 rounded-2xl p-4 shadow-xl">
        <h2 className="text-lg font-bold mb-3 flex items-center gap-2">
          <div className="p-1.5 bg-emerald-500/20 rounded-lg">
            <BarChart3 size={18} className="text-emerald-400" />
          </div>
          Liquidez Anual {ano}
        </h2>

        <div className="bg-slate-700/50 rounded-lg p-4 mb-4 border border-slate-600">
          <div className="grid grid-cols-2 gap-4 mb-3">
            <div>
              <p className="text-xs text-gray-400">Bruto</p>
              <p className="text-xl font-bold text-blue-400">{formatarMoeda(liquidezAnual.bruto)}</p>
            </div>
            <div>
              <p className="text-xs text-gray-400">Impostos</p>
              <p className="text-xl font-bold text-red-400">-{formatarMoeda(liquidezAnual.impostos)}</p>
            </div>
          </div>
          <div className="pt-3 border-t border-slate-600">
            <p className="text-xs text-gray-400">Liquido</p>
            <p className="text-2xl font-bold text-emerald-400">{formatarMoeda(liquidezAnual.liquido)}</p>
          </div>
        </div>

        <div className="space-y-3">
          <div className="bg-purple-900/30 rounded-lg p-4 border border-purple-700">
            <p className="text-xs text-purple-300 mb-1">Empresa (20%)</p>
            <p className="text-xl font-bold text-purple-400">{formatarMoeda(liquidezAnual.empresaReserva)}</p>
          </div>

          <div className="rounded-lg p-4 bg-emerald-900/40 border-2 border-emerald-500">
            <p className="text-xs text-emerald-300 mb-1">{primeiroNome} (40%)</p>
            <p className="text-lg font-bold text-emerald-400">{formatarMoeda(liquidezAnual.socio)}</p>
            <p className="text-xs text-gray-400">~{formatarMoeda(liquidezAnual.socio / 12)}/mes</p>
          </div>
        </div>

        {/* Grafico simplificado por mes */}
        <div className="mt-4">
          <h3 className="text-sm font-semibold mb-2">Receita por Mes</h3>
          <div className="space-y-1">
            {dadosMes.map((d, i) => (
              <div key={i} className="flex items-center gap-2">
                <span className="text-xs text-gray-400 w-12">{d.mes.slice(0, 3)}</span>
                <div className="flex-1 bg-slate-700 rounded-full h-4 overflow-hidden">
                  <div
                    className="bg-gradient-to-r from-emerald-500 to-cyan-500 h-full rounded-full transition-all duration-500"
                    style={{ width: `${Math.min((d.liquido / Math.max(...dadosMes.map(x => x.liquido))) * 100, 100)}%` }}
                  />
                </div>
                <span className="text-xs font-semibold w-20 text-right">{formatarMoeda(d.liquido)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default Resumo;
