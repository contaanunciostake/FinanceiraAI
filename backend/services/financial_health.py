"""
Financial Health Calculator Service
Calculates comprehensive financial health score based on multiple factors
"""

import anthropic
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import statistics


class FinancialHealthCalculator:
    """
    Calculates a comprehensive financial health score (0-100) based on:
    - Taxa de poupanca (savings rate)
    - Reserva de emergencia (emergency fund coverage)
    - Diversificacao de investimentos (investment diversification)
    - Crescimento patrimonial (net worth growth)
    - Relacao divida/renda (debt-to-income ratio)
    - Regularidade de receitas (income regularity)
    """

    # Pesos para cada componente do score (total = 100)
    PESOS = {
        "taxa_poupanca": 20,
        "reserva_emergencia": 20,
        "diversificacao": 15,
        "crescimento_patrimonial": 15,
        "divida_renda": 15,
        "regularidade_receitas": 15
    }

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

    def calcular_score_completo(
        self,
        receitas: List[Dict],
        despesas: List[Dict],
        investimentos: List[Dict],
        dividas: Optional[List[Dict]] = None,
        historico_patrimonial: Optional[List[Dict]] = None,
        meta_config: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Calcula o score de saude financeira completo com todos os componentes.

        Args:
            receitas: Lista de receitas do usuario
            despesas: Lista de despesas do usuario
            investimentos: Lista de investimentos do usuario
            dividas: Lista de dividas (opcional)
            historico_patrimonial: Historico de patrimonio para calcular crescimento
            meta_config: Configuracao de metas do usuario

        Returns:
            Dicionario com score, componentes, pontos fortes/fracos e recomendacoes
        """
        # Calcular metricas base
        total_receitas = sum(r.get('valor_bruto', 0) for r in receitas if r.get('ativo', True))
        total_despesas = sum(d.get('valor', 0) for d in despesas if d.get('ativo', True))
        total_investido = sum(i.get('valor_investido', 0) for i in investimentos)
        total_patrimonio = sum(
            i.get('quantidade_cotas', 0) * i.get('preco_atual', 0)
            for i in investimentos
        )
        total_dividas = sum(d.get('valor', 0) for d in (dividas or []))

        # Calcular despesas fixas mensais (para reserva de emergencia)
        despesas_fixas = sum(
            d.get('valor', 0) for d in despesas
            if d.get('ativo', True) and d.get('tipo') == 'fixa'
        )
        if despesas_fixas == 0:
            despesas_fixas = total_despesas * 0.6  # Estimar 60% como fixas

        # Calcular cada componente
        componentes = {}

        # 1. Taxa de Poupanca
        componentes['taxa_poupanca'] = self._calcular_taxa_poupanca(
            total_receitas, total_despesas
        )

        # 2. Reserva de Emergencia
        componentes['reserva_emergencia'] = self._calcular_reserva_emergencia(
            investimentos, despesas_fixas
        )

        # 3. Diversificacao de Investimentos
        componentes['diversificacao'] = self._calcular_diversificacao(investimentos)

        # 4. Crescimento Patrimonial
        componentes['crescimento_patrimonial'] = self._calcular_crescimento(
            investimentos, historico_patrimonial
        )

        # 5. Relacao Divida/Renda
        componentes['divida_renda'] = self._calcular_divida_renda(
            total_dividas, total_receitas
        )

        # 6. Regularidade de Receitas
        componentes['regularidade_receitas'] = self._calcular_regularidade(receitas)

        # Calcular score final ponderado
        score_final = sum(
            componentes[key]['score'] * (self.PESOS[key] / 100)
            for key in componentes
        )

        # Identificar pontos fortes e fracos
        pontos_fortes = self._identificar_pontos_fortes(componentes)
        pontos_fracos = self._identificar_pontos_fracos(componentes)

        # Dados para auditoria e calculo
        dados_calculo = {
            "total_receitas": total_receitas,
            "total_despesas": total_despesas,
            "total_investido": total_investido,
            "total_patrimonio": total_patrimonio,
            "total_dividas": total_dividas,
            "despesas_fixas_mensais": despesas_fixas,
            "num_investimentos": len(investimentos),
            "num_receitas": len(receitas),
            "num_despesas": len(despesas)
        }

        # Comparacao com metas
        meta_comparacao = None
        if meta_config:
            meta_comparacao = self._comparar_com_metas(
                total_patrimonio, meta_config, score_final
            )

        return {
            "score": round(score_final, 1),
            "componentes": componentes,
            "pontos_fortes": pontos_fortes,
            "pontos_fracos": pontos_fracos,
            "dados_calculo": dados_calculo,
            "meta_comparacao": meta_comparacao
        }

    def _calcular_taxa_poupanca(
        self,
        receitas: float,
        despesas: float
    ) -> Dict[str, Any]:
        """Calcula score baseado na taxa de poupanca (receita - despesas) / receita"""
        if receitas <= 0:
            return {
                "score": 0,
                "valor": 0,
                "peso": self.PESOS['taxa_poupanca'],
                "descricao": "Sem receitas registradas",
                "meta_ideal": "Poupar pelo menos 20% da renda"
            }

        taxa = (receitas - despesas) / receitas

        # Score baseado na taxa de poupanca
        # < 0% = 0, 0-10% = 20-40, 10-20% = 40-70, 20-30% = 70-90, >30% = 90-100
        if taxa < 0:
            score = max(0, 20 + (taxa * 100))  # Negativo reduz o score
        elif taxa < 0.1:
            score = 20 + (taxa / 0.1) * 20  # 0-10% -> 20-40
        elif taxa < 0.2:
            score = 40 + ((taxa - 0.1) / 0.1) * 30  # 10-20% -> 40-70
        elif taxa < 0.3:
            score = 70 + ((taxa - 0.2) / 0.1) * 20  # 20-30% -> 70-90
        else:
            score = min(100, 90 + ((taxa - 0.3) / 0.2) * 10)  # >30% -> 90-100

        return {
            "score": round(score, 1),
            "valor": round(taxa * 100, 1),
            "peso": self.PESOS['taxa_poupanca'],
            "descricao": f"Taxa de poupanca de {round(taxa * 100, 1)}%",
            "meta_ideal": "Poupar pelo menos 20% da renda"
        }

    def _calcular_reserva_emergencia(
        self,
        investimentos: List[Dict],
        despesas_mensais: float
    ) -> Dict[str, Any]:
        """Calcula score baseado em meses de despesas cobertos pela reserva"""
        # Considerar renda fixa e tesouro como reserva de emergencia
        reserva = sum(
            i.get('quantidade_cotas', 0) * i.get('preco_atual', 0)
            for i in investimentos
            if i.get('tipo') in ['RENDA_FIXA', 'TESOURO']
        )

        if despesas_mensais <= 0:
            despesas_mensais = 5000  # Valor padrao para evitar divisao por zero

        meses_cobertos = reserva / despesas_mensais

        # Score baseado nos meses cobertos
        # 0 meses = 0, 3 meses = 50, 6 meses = 80, 12+ meses = 100
        if meses_cobertos < 1:
            score = meses_cobertos * 20
        elif meses_cobertos < 3:
            score = 20 + ((meses_cobertos - 1) / 2) * 30
        elif meses_cobertos < 6:
            score = 50 + ((meses_cobertos - 3) / 3) * 30
        elif meses_cobertos < 12:
            score = 80 + ((meses_cobertos - 6) / 6) * 20
        else:
            score = 100

        return {
            "score": round(score, 1),
            "valor": round(meses_cobertos, 1),
            "peso": self.PESOS['reserva_emergencia'],
            "descricao": f"{round(meses_cobertos, 1)} meses de despesas cobertos",
            "meta_ideal": "Ter 6-12 meses de despesas em reserva",
            "valor_reserva": round(reserva, 2)
        }

    def _calcular_diversificacao(self, investimentos: List[Dict]) -> Dict[str, Any]:
        """Calcula score baseado na diversificacao dos investimentos"""
        if not investimentos:
            return {
                "score": 0,
                "valor": 0,
                "peso": self.PESOS['diversificacao'],
                "descricao": "Sem investimentos",
                "meta_ideal": "Diversificar entre pelo menos 4 tipos de ativos"
            }

        # Agrupar por tipo
        tipos = defaultdict(float)
        total = 0
        for inv in investimentos:
            valor = inv.get('quantidade_cotas', 0) * inv.get('preco_atual', 0)
            tipos[inv.get('tipo', 'OUTRO')] += valor
            total += valor

        if total == 0:
            return {
                "score": 0,
                "valor": 0,
                "peso": self.PESOS['diversificacao'],
                "descricao": "Sem valor investido",
                "meta_ideal": "Diversificar entre pelo menos 4 tipos de ativos"
            }

        # Calcular percentuais
        percentuais = {k: v / total for k, v in tipos.items()}

        # Calcular indice de diversificacao (baseado em Herfindahl-Hirschman)
        # HHI varia de 0 (muito diversificado) a 1 (concentrado em um tipo)
        hhi = sum(p ** 2 for p in percentuais.values())

        # Numero de tipos diferentes
        num_tipos = len(tipos)

        # Score considera HHI e numero de tipos
        # HHI baixo + muitos tipos = score alto
        score_hhi = (1 - hhi) * 60  # Maximo 60 pontos por diversificacao
        score_tipos = min(40, num_tipos * 10)  # Maximo 40 pontos por tipos
        score = score_hhi + score_tipos

        return {
            "score": round(min(100, score), 1),
            "valor": num_tipos,
            "peso": self.PESOS['diversificacao'],
            "descricao": f"{num_tipos} tipos de investimentos",
            "meta_ideal": "Diversificar entre pelo menos 4 tipos de ativos",
            "distribuicao": {k: round(v * 100, 1) for k, v in percentuais.items()},
            "hhi": round(hhi, 3)
        }

    def _calcular_crescimento(
        self,
        investimentos: List[Dict],
        historico: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """Calcula score baseado no crescimento patrimonial"""
        patrimonio_atual = sum(
            i.get('quantidade_cotas', 0) * i.get('preco_atual', 0)
            for i in investimentos
        )

        total_investido = sum(i.get('valor_investido', 0) for i in investimentos)

        if total_investido <= 0:
            return {
                "score": 50,  # Score neutro se nao ha investimentos
                "valor": 0,
                "peso": self.PESOS['crescimento_patrimonial'],
                "descricao": "Sem investimentos para avaliar crescimento",
                "meta_ideal": "Crescimento real acima da inflacao (IPCA + 2%)"
            }

        # Calcular ROI geral
        roi = ((patrimonio_atual - total_investido) / total_investido) * 100

        # Score baseado no ROI
        # ROI negativo = 0-40, ROI 0-10% = 40-60, 10-20% = 60-80, >20% = 80-100
        if roi < -20:
            score = 0
        elif roi < 0:
            score = 20 + (roi / -20) * 20
        elif roi < 10:
            score = 40 + (roi / 10) * 20
        elif roi < 20:
            score = 60 + ((roi - 10) / 10) * 20
        else:
            score = min(100, 80 + ((roi - 20) / 30) * 20)

        return {
            "score": round(score, 1),
            "valor": round(roi, 2),
            "peso": self.PESOS['crescimento_patrimonial'],
            "descricao": f"ROI de {round(roi, 2)}%",
            "meta_ideal": "Crescimento real acima da inflacao (IPCA + 2%)",
            "patrimonio_atual": round(patrimonio_atual, 2),
            "total_investido": round(total_investido, 2)
        }

    def _calcular_divida_renda(
        self,
        total_dividas: float,
        receita_mensal: float
    ) -> Dict[str, Any]:
        """Calcula score baseado na relacao divida/renda"""
        if receita_mensal <= 0:
            receita_mensal = 5000  # Valor padrao

        # Calcular renda anual
        renda_anual = receita_mensal * 12

        if total_dividas <= 0:
            return {
                "score": 100,
                "valor": 0,
                "peso": self.PESOS['divida_renda'],
                "descricao": "Sem dividas registradas",
                "meta_ideal": "Manter dividas abaixo de 30% da renda anual"
            }

        relacao = (total_dividas / renda_anual) * 100

        # Score baseado na relacao (quanto menor, melhor)
        # 0-15% = 100-90, 15-30% = 90-70, 30-50% = 70-40, >50% = 40-0
        if relacao <= 15:
            score = 100 - (relacao / 15) * 10
        elif relacao <= 30:
            score = 90 - ((relacao - 15) / 15) * 20
        elif relacao <= 50:
            score = 70 - ((relacao - 30) / 20) * 30
        else:
            score = max(0, 40 - ((relacao - 50) / 50) * 40)

        return {
            "score": round(score, 1),
            "valor": round(relacao, 1),
            "peso": self.PESOS['divida_renda'],
            "descricao": f"Dividas representam {round(relacao, 1)}% da renda anual",
            "meta_ideal": "Manter dividas abaixo de 30% da renda anual"
        }

    def _calcular_regularidade(self, receitas: List[Dict]) -> Dict[str, Any]:
        """Calcula score baseado na regularidade das receitas"""
        if not receitas:
            return {
                "score": 0,
                "valor": 0,
                "peso": self.PESOS['regularidade_receitas'],
                "descricao": "Sem receitas registradas",
                "meta_ideal": "Ter receitas mensais regulares"
            }

        # Contar receitas recorrentes vs unicas
        receitas_ativas = [r for r in receitas if r.get('ativo', True)]
        receitas_mensais = [r for r in receitas_ativas if r.get('tipo') == 'mensal']
        receitas_unicas = [r for r in receitas_ativas if r.get('tipo') == 'unica']

        valor_mensal = sum(r.get('valor_bruto', 0) for r in receitas_mensais)
        valor_unico = sum(r.get('valor_bruto', 0) for r in receitas_unicas)
        total = valor_mensal + valor_unico

        if total == 0:
            return {
                "score": 0,
                "valor": 0,
                "peso": self.PESOS['regularidade_receitas'],
                "descricao": "Sem valor de receitas",
                "meta_ideal": "Ter receitas mensais regulares"
            }

        # Percentual de receita recorrente
        perc_recorrente = (valor_mensal / total) * 100

        # Score baseado na recorrencia
        # <30% = 0-40, 30-60% = 40-70, 60-80% = 70-90, >80% = 90-100
        if perc_recorrente < 30:
            score = (perc_recorrente / 30) * 40
        elif perc_recorrente < 60:
            score = 40 + ((perc_recorrente - 30) / 30) * 30
        elif perc_recorrente < 80:
            score = 70 + ((perc_recorrente - 60) / 20) * 20
        else:
            score = 90 + ((perc_recorrente - 80) / 20) * 10

        return {
            "score": round(score, 1),
            "valor": round(perc_recorrente, 1),
            "peso": self.PESOS['regularidade_receitas'],
            "descricao": f"{round(perc_recorrente, 1)}% da receita e recorrente",
            "meta_ideal": "Ter receitas mensais regulares",
            "num_fontes_recorrentes": len(receitas_mensais)
        }

    def _identificar_pontos_fortes(
        self,
        componentes: Dict[str, Dict]
    ) -> List[Dict[str, str]]:
        """Identifica pontos fortes baseado nos componentes com score alto"""
        pontos_fortes = []

        mensagens = {
            "taxa_poupanca": {
                "titulo": "Excelente taxa de poupanca",
                "impacto": "Voce esta construindo patrimonio de forma consistente"
            },
            "reserva_emergencia": {
                "titulo": "Reserva de emergencia solida",
                "impacto": "Voce tem seguranca financeira para imprevistos"
            },
            "diversificacao": {
                "titulo": "Carteira bem diversificada",
                "impacto": "Seus riscos estao bem distribuidos entre diferentes ativos"
            },
            "crescimento_patrimonial": {
                "titulo": "Bom crescimento do patrimonio",
                "impacto": "Seus investimentos estao gerando retornos positivos"
            },
            "divida_renda": {
                "titulo": "Baixo endividamento",
                "impacto": "Voce tem capacidade financeira para novos investimentos"
            },
            "regularidade_receitas": {
                "titulo": "Receitas estaveis e previsveis",
                "impacto": "Facilita o planejamento financeiro de longo prazo"
            }
        }

        for key, comp in componentes.items():
            if comp['score'] >= 70:
                pontos_fortes.append({
                    "titulo": mensagens[key]["titulo"],
                    "descricao": comp['descricao'],
                    "impacto": mensagens[key]["impacto"],
                    "score": comp['score']
                })

        return sorted(pontos_fortes, key=lambda x: x['score'], reverse=True)

    def _identificar_pontos_fracos(
        self,
        componentes: Dict[str, Dict]
    ) -> List[Dict[str, str]]:
        """Identifica pontos fracos baseado nos componentes com score baixo"""
        pontos_fracos = []

        sugestoes = {
            "taxa_poupanca": {
                "titulo": "Taxa de poupanca baixa",
                "impacto": "Dificuldade em construir patrimonio",
                "sugestao": "Revise despesas variaveis e busque reduzir 10% dos gastos"
            },
            "reserva_emergencia": {
                "titulo": "Reserva de emergencia insuficiente",
                "impacto": "Vulnerabilidade a imprevistos financeiros",
                "sugestao": "Priorize construir reserva de 6 meses de despesas em renda fixa"
            },
            "diversificacao": {
                "titulo": "Carteira pouco diversificada",
                "impacto": "Risco concentrado em poucos ativos",
                "sugestao": "Considere adicionar outros tipos de investimentos"
            },
            "crescimento_patrimonial": {
                "titulo": "Crescimento patrimonial limitado",
                "impacto": "Patrimonio nao esta crescendo adequadamente",
                "sugestao": "Avalie a qualidade dos investimentos e considere rebalancear"
            },
            "divida_renda": {
                "titulo": "Alto nivel de endividamento",
                "impacto": "Comprometimento da renda com dividas",
                "sugestao": "Priorize quitar dividas com juros mais altos"
            },
            "regularidade_receitas": {
                "titulo": "Receitas irregulares",
                "impacto": "Dificuldade em planejar financas",
                "sugestao": "Busque fontes de renda recorrente ou passive income"
            }
        }

        for key, comp in componentes.items():
            if comp['score'] < 50:
                pontos_fracos.append({
                    "titulo": sugestoes[key]["titulo"],
                    "descricao": comp['descricao'],
                    "impacto": sugestoes[key]["impacto"],
                    "sugestao": sugestoes[key]["sugestao"],
                    "score": comp['score']
                })

        return sorted(pontos_fracos, key=lambda x: x['score'])

    def _comparar_com_metas(
        self,
        patrimonio_atual: float,
        meta_config: Dict,
        score_atual: float
    ) -> Dict[str, Any]:
        """Compara situacao atual com as metas do usuario"""
        meta_valor = meta_config.get('meta_valor', 1000000)
        meta_prazo = meta_config.get('meta_prazo')

        percentual_alcancado = (patrimonio_atual / meta_valor) * 100 if meta_valor > 0 else 0
        falta = max(0, meta_valor - patrimonio_atual)

        resultado = {
            "meta_valor": meta_valor,
            "percentual_alcancado": round(percentual_alcancado, 2),
            "valor_faltante": round(falta, 2),
            "patrimonio_atual": round(patrimonio_atual, 2)
        }

        if meta_prazo:
            try:
                if isinstance(meta_prazo, str):
                    meta_prazo = datetime.fromisoformat(meta_prazo.replace('Z', '+00:00'))

                dias_restantes = (meta_prazo - datetime.now()).days
                if dias_restantes > 0:
                    meses_restantes = dias_restantes / 30
                    aporte_mensal_necessario = falta / meses_restantes if meses_restantes > 0 else 0
                    resultado["dias_restantes"] = dias_restantes
                    resultado["meses_restantes"] = round(meses_restantes, 1)
                    resultado["aporte_mensal_necessario"] = round(aporte_mensal_necessario, 2)
                else:
                    resultado["prazo_vencido"] = True
            except (ValueError, TypeError):
                pass

        return resultado

    def gerar_recomendacoes_ia(
        self,
        score_resultado: Dict[str, Any],
        dados_usuario: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Gera recomendacoes personalizadas usando Claude AI

        Args:
            score_resultado: Resultado do calculo de score
            dados_usuario: Dados adicionais do usuario

        Returns:
            Dicionario com recomendacoes, proximos passos e insights
        """
        if not self.client:
            return self._recomendacoes_mock(score_resultado)

        prompt = f"""
        Voce e um consultor financeiro experiente analisando a saude financeira de um cliente brasileiro.

        DADOS FINANCEIROS DO CLIENTE:
        - Score de saude financeira: {score_resultado['score']}/100

        COMPONENTES DO SCORE:
        {json.dumps(score_resultado['componentes'], indent=2, ensure_ascii=False)}

        PONTOS FORTES:
        {json.dumps(score_resultado['pontos_fortes'], indent=2, ensure_ascii=False)}

        PONTOS FRACOS:
        {json.dumps(score_resultado['pontos_fracos'], indent=2, ensure_ascii=False)}

        DADOS DE CALCULO:
        {json.dumps(score_resultado['dados_calculo'], indent=2, ensure_ascii=False)}

        {f"COMPARACAO COM META: {json.dumps(score_resultado['meta_comparacao'], indent=2, ensure_ascii=False)}" if score_resultado.get('meta_comparacao') else ""}

        Com base nesses dados, gere recomendacoes personalizadas.

        Retorne APENAS um JSON valido (sem markdown) com a seguinte estrutura:
        {{
            "recomendacoes": [
                {{
                    "titulo": "titulo curto da recomendacao",
                    "descricao": "descricao detalhada do que fazer e por que",
                    "prioridade": "alta/media/baixa",
                    "categoria": "poupanca/investimento/divida/emergencia/receita",
                    "impacto_esperado": "descricao do impacto esperado"
                }}
            ],
            "proximos_passos": [
                {{
                    "acao": "acao especifica e acionavel",
                    "prazo": "imediato/esta semana/este mes/proximo trimestre",
                    "impacto_esperado": "como isso vai melhorar a situacao"
                }}
            ],
            "insight_principal": "um insight importante e personalizado sobre a situacao financeira",
            "projecao": "descricao de como estara a situacao em 12 meses se seguir as recomendacoes"
        }}

        Seja especifico, pratico e realista. Use valores e percentuais quando possivel.
        Considere o contexto brasileiro (CDI, IPCA, FIIs, etc).
        """

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}]
            )

            result = response.content[0].text
            return json.loads(result)
        except Exception as e:
            print(f"Erro ao gerar recomendacoes com IA: {e}")
            return self._recomendacoes_mock(score_resultado)

    def _recomendacoes_mock(self, score_resultado: Dict[str, Any]) -> Dict[str, Any]:
        """Gera recomendacoes padroes quando a API nao esta disponivel"""
        recomendacoes = []
        proximos_passos = []

        # Analisar pontos fracos e gerar recomendacoes
        for ponto in score_resultado.get('pontos_fracos', []):
            recomendacoes.append({
                "titulo": f"Melhorar: {ponto['titulo']}",
                "descricao": ponto['sugestao'],
                "prioridade": "alta" if ponto['score'] < 30 else "media",
                "categoria": "geral",
                "impacto_esperado": f"Pode aumentar o score em ate {20 - ponto['score']//5} pontos"
            })

        # Adicionar recomendacoes padroes
        if score_resultado['score'] < 50:
            proximos_passos = [
                {
                    "acao": "Listar todas as despesas do ultimo mes",
                    "prazo": "esta semana",
                    "impacto_esperado": "Identificar onde cortar gastos"
                },
                {
                    "acao": "Definir meta de economia mensal de 10%",
                    "prazo": "imediato",
                    "impacto_esperado": "Iniciar construcao de reserva"
                }
            ]
        else:
            proximos_passos = [
                {
                    "acao": "Revisar alocacao de investimentos",
                    "prazo": "este mes",
                    "impacto_esperado": "Otimizar retornos"
                },
                {
                    "acao": "Aumentar aporte mensal em 5%",
                    "prazo": "proximo mes",
                    "impacto_esperado": "Acelerar crescimento patrimonial"
                }
            ]

        return {
            "recomendacoes": recomendacoes[:5],  # Limitar a 5 recomendacoes
            "proximos_passos": proximos_passos,
            "insight_principal": f"Seu score de {score_resultado['score']} indica que ha espaco para melhorias. Configure a API Claude para recomendacoes personalizadas.",
            "projecao": "Com ajustes consistentes, voce pode melhorar seu score em 10-15 pontos nos proximos 6 meses."
        }

    def calcular_tendencia(
        self,
        score_atual: float,
        historico_scores: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calcula a tendencia do score com base no historico

        Args:
            score_atual: Score atual calculado
            historico_scores: Lista de snapshots anteriores

        Returns:
            Dicionario com tendencia, variacao e analise
        """
        if not historico_scores:
            return {
                "tendencia": "estavel",
                "variacao": 0,
                "descricao": "Primeiro calculo de score"
            }

        # Ordenar por data (mais recente primeiro)
        historico = sorted(
            historico_scores,
            key=lambda x: x.get('created_at', ''),
            reverse=True
        )

        score_anterior = historico[0].get('score', score_atual)
        variacao = score_atual - score_anterior

        # Calcular media dos ultimos 3 scores para tendencia
        ultimos_scores = [h.get('score', 0) for h in historico[:3]]
        media_historica = statistics.mean(ultimos_scores) if ultimos_scores else score_atual

        if variacao > 5:
            tendencia = "melhorando"
            descricao = f"Score subiu {round(variacao, 1)} pontos"
        elif variacao < -5:
            tendencia = "piorando"
            descricao = f"Score caiu {round(abs(variacao), 1)} pontos"
        else:
            tendencia = "estavel"
            descricao = "Score manteve-se estavel"

        return {
            "tendencia": tendencia,
            "variacao": round(variacao, 1),
            "descricao": descricao,
            "score_anterior": round(score_anterior, 1),
            "media_historica": round(media_historica, 1)
        }
