import { useState, useMemo } from 'react';

const frasesMotivacionais = [
  { emoji: "🚀", texto: "{nome}, cada real investido hoje e um passo para seu primeiro milhao!" },
  { emoji: "💪", texto: "{nome}, voce esta construindo um imperio. Continue!" },
  { emoji: "🎯", texto: "{nome}, foco no objetivo! O milhao esta mais perto do que voce imagina." },
  { emoji: "⭐", texto: "{nome}, a ansiedade e so empolgacao disfarcada. Use como combustivel!" },
  { emoji: "🔥", texto: "{nome}, voce nao esta correndo atras do dinheiro, esta construindo liberdade!" },
  { emoji: "💎", texto: "{nome}, diamantes sao formados sob pressao. Voce esta brilhando!" },
  { emoji: "🌟", texto: "{nome}, cada cliente novo e uma semente do seu futuro milionario!" },
  { emoji: "🏆", texto: "{nome}, campeoes nao desistem. E voce e um campeao!" },
  { emoji: "💰", texto: "{nome}, o primeiro milhao e o mais dificil. O segundo vem mais rapido!" },
  { emoji: "🎉", texto: "{nome}, celebre cada conquista! Voce merece!" },
  { emoji: "🧠", texto: "{nome}, mente positiva atrai resultados positivos!" },
  { emoji: "⚡", texto: "{nome}, sua energia e contagiante. Use isso a seu favor!" },
  { emoji: "🌈", texto: "{nome}, apos a tempestade vem o arco-iris. Continue firme!" },
  { emoji: "🎯", texto: "{nome}, metas claras, resultados claros. Voce tem as duas!" },
  { emoji: "💪", texto: "{nome}, forca nao e nunca cair, e levantar toda vez!" },
  { emoji: "🚀", texto: "{nome}, voce esta no caminho certo. Confie no processo!" },
  { emoji: "⭐", texto: "{nome}, seja a melhor versao de voce hoje!" },
  { emoji: "🔥", texto: "{nome}, o fogo da determinacao queima dentro de voce!" },
  { emoji: "💎", texto: "{nome}, voce e raro e valioso. Nunca esqueca disso!" },
  { emoji: "🌟", texto: "{nome}, seu potencial e ilimitado. Acredite!" },
  { emoji: "🏆", texto: "{nome}, vitorias sao construidas dia apos dia!" },
  { emoji: "💰", texto: "{nome}, riqueza e mentalidade antes de ser conta bancaria!" },
  { emoji: "🎉", texto: "{nome}, hoje e um otimo dia para prosperar!" },
  { emoji: "🧠", texto: "{nome}, sua inteligencia financeira esta evoluindo!" },
  { emoji: "⚡", texto: "{nome}, velocidade com direcao e progresso!" },
  { emoji: "🌈", texto: "{nome}, pinte seu futuro com cores vibrantes!" },
  { emoji: "🎯", texto: "{nome}, precisao no objetivo, sucesso no resultado!" },
  { emoji: "💪", texto: "{nome}, musculos financeiros ficam mais fortes com treino!" },
  { emoji: "🚀", texto: "{nome}, decole para o sucesso! O ceu nao e o limite!" },
  { emoji: "⭐", texto: "{nome}, voce e a estrela da sua propria historia!" },
  { emoji: "🔥", texto: "{nome}, mantenha o fogo aceso! A vitoria esta proxima!" }
];

export function useMotivation(nome = 'Usuario') {
  const fraseDodia = useMemo(() => {
    const dia = new Date().getDate();
    const frase = frasesMotivacionais[(dia - 1) % 31];
    return {
      emoji: frase.emoji,
      texto: frase.texto.replace('{nome}', nome)
    };
  }, [nome]);

  const calcularProgressoMilhao = (patrimonioAtual) => {
    const meta = 1000000;
    const falta = meta - patrimonioAtual;
    const percentual = (patrimonioAtual / meta) * 100;

    if (falta <= 0) {
      const proximaMeta = 2000000;
      return {
        atingido: true,
        patrimonioAtual,
        proximaMeta,
        faltaProximaMeta: proximaMeta - patrimonioAtual,
        percentualProximaMeta: (patrimonioAtual / proximaMeta) * 100
      };
    }

    return {
      atingido: false,
      patrimonioAtual,
      falta,
      percentual: Math.min(percentual, 100),
      meta
    };
  };

  return {
    fraseDodia,
    frasesMotivacionais,
    calcularProgressoMilhao
  };
}

export default useMotivation;
