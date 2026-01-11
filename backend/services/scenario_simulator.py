"""
Financial Scenario Simulator with AI
Uses Claude Opus with extended thinking for complex financial projections
"""
import anthropic
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from decimal import Decimal
import math


class TipoCenario:
    """Scenario types supported by the simulator"""
    AUMENTAR_INVESTIMENTOS = "aumentar_investimentos"
    PERDER_EMPREGO = "perder_emprego"
    SELIC_MUDANCA = "selic_mudanca"
    COMPRAR_IMOVEL = "comprar_imovel"
    TER_FILHO = "ter_filho"
    ATINGIR_META = "atingir_meta"
    APOSENTADORIA = "aposentadoria"
    CUSTOM = "custom"


class ScenarioSimulator:
    """
    Simulates financial scenarios using user's real data and AI analysis.
    Uses Claude Opus with extended thinking for complex multi-year projections.
    """

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

        # Economic constants (can be updated)
        self.selic_atual = 0.1375  # 13.75% a.a.
        self.ipca_estimado = 0.045  # 4.5% a.a.
        self.cdi_spread = 0.001  # 0.1% spread over Selic

        # Scenario templates
        self.templates = self._get_scenario_templates()

    def _get_scenario_templates(self) -> List[Dict[str, Any]]:
        """Returns predefined scenario templates"""
        return [
            {
                "id": "aumentar_investimentos",
                "titulo": "Aumentar Investimentos",
                "descricao": "Simule o impacto de aumentar seus investimentos mensais",
                "pergunta_padrao": "E se eu aumentar investimentos em X%?",
                "parametros": ["percentual_aumento"],
                "tipo": TipoCenario.AUMENTAR_INVESTIMENTOS,
                "icone": "trending_up"
            },
            {
                "id": "perder_emprego",
                "titulo": "Perda de Emprego",
                "descricao": "Analise sua resiliencia financeira em caso de desemprego",
                "pergunta_padrao": "E se eu perder o emprego?",
                "parametros": ["meses_reserva"],
                "tipo": TipoCenario.PERDER_EMPREGO,
                "icone": "work_off"
            },
            {
                "id": "selic_mudanca",
                "titulo": "Mudanca na Taxa Selic",
                "descricao": "Veja como mudancas na Selic afetam seus investimentos",
                "pergunta_padrao": "E se a Selic subir/cair para X%?",
                "parametros": ["nova_selic"],
                "tipo": TipoCenario.SELIC_MUDANCA,
                "icone": "percent"
            },
            {
                "id": "comprar_imovel",
                "titulo": "Compra de Imovel",
                "descricao": "Avalie a viabilidade de comprar um imovel",
                "pergunta_padrao": "E se eu comprar um imovel de R$X?",
                "parametros": ["valor_imovel", "entrada_percentual", "prazo_anos"],
                "tipo": TipoCenario.COMPRAR_IMOVEL,
                "icone": "home"
            },
            {
                "id": "ter_filho",
                "titulo": "Ter um Filho",
                "descricao": "Planeje financeiramente a chegada de um filho",
                "pergunta_padrao": "E se eu tiver um filho?",
                "parametros": ["escola_particular", "plano_saude"],
                "tipo": TipoCenario.TER_FILHO,
                "icone": "child_care"
            },
            {
                "id": "atingir_meta",
                "titulo": "Atingir Meta Financeira",
                "descricao": "Calcule quando voce atingira sua meta",
                "pergunta_padrao": "Quando vou atingir R$1 milhao?",
                "parametros": ["valor_meta"],
                "tipo": TipoCenario.ATINGIR_META,
                "icone": "flag"
            },
            {
                "id": "aposentadoria",
                "titulo": "Aposentadoria",
                "descricao": "Avalie se voce pode se aposentar na idade desejada",
                "pergunta_padrao": "Posso me aposentar aos X anos?",
                "parametros": ["idade_aposentadoria", "renda_desejada"],
                "tipo": TipoCenario.APOSENTADORIA,
                "icone": "beach_access"
            }
        ]

    def get_templates(self) -> List[Dict[str, Any]]:
        """Returns scenario templates for the frontend"""
        return self.templates

    def simulate(
        self,
        user_id: int,
        pergunta: str,
        tipo_cenario: str,
        parametros: Dict[str, Any],
        dados_financeiros: Dict[str, Any],
        projecao_meses: int = 60
    ) -> Dict[str, Any]:
        """
        Main simulation method - simulates a financial scenario

        Args:
            user_id: User ID
            pergunta: Original question from user
            tipo_cenario: Type of scenario
            parametros: Scenario-specific parameters
            dados_financeiros: User's current financial data
            projecao_meses: Projection period in months (default 60 = 5 years)

        Returns:
            Complete simulation result with projections and recommendations
        """
        # Validate and prepare base financial data
        base_data = self._prepare_base_data(dados_financeiros)

        # Calculate current financial health score
        score_atual = self._calcular_score_saude(base_data)

        # Run scenario-specific simulation
        resultado_cenario = self._run_scenario(
            tipo_cenario,
            parametros,
            base_data,
            projecao_meses
        )

        # Calculate projected financial health score
        score_projetado = self._calcular_score_saude(resultado_cenario["dados_projetados"])

        # Get AI analysis with extended thinking for complex scenarios
        analise_ia = self._get_ai_analysis(
            pergunta,
            tipo_cenario,
            parametros,
            base_data,
            resultado_cenario,
            projecao_meses
        )

        # Build complete result
        resultado = {
            "pergunta": pergunta,
            "tipo_cenario": tipo_cenario,
            "parametros": parametros,
            "projecao_meses": projecao_meses,
            "data_simulacao": datetime.utcnow().isoformat(),

            # Financial projections
            "projecao": {
                "curto_prazo": self._extract_projection(resultado_cenario, 0, 12),
                "medio_prazo": self._extract_projection(resultado_cenario, 12, 36),
                "longo_prazo": self._extract_projection(resultado_cenario, 36, projecao_meses)
            },

            # Health score impact
            "impacto_score": {
                "score_atual": score_atual,
                "score_projetado": score_projetado,
                "variacao": score_projetado - score_atual,
                "classificacao_atual": self._classificar_score(score_atual),
                "classificacao_projetada": self._classificar_score(score_projetado)
            },

            # Risks identified
            "riscos": resultado_cenario.get("riscos", []),

            # AI recommendations
            "recomendacoes": analise_ia.get("recomendacoes", []),

            # Detailed analysis
            "analise_detalhada": analise_ia.get("analise", ""),

            # Monthly projections chart data
            "grafico_projecao": resultado_cenario.get("projecao_mensal", []),

            # Key metrics
            "metricas_chave": resultado_cenario.get("metricas", {}),

            # Viability assessment
            "viabilidade": analise_ia.get("viabilidade", {
                "possivel": True,
                "confianca": 0.7,
                "condicoes": []
            })
        }

        return resultado

    def _prepare_base_data(self, dados_financeiros: Dict[str, Any]) -> Dict[str, Any]:
        """Prepares and validates base financial data"""
        receitas = dados_financeiros.get("receitas", [])
        despesas = dados_financeiros.get("despesas", [])
        investimentos = dados_financeiros.get("investimentos", [])

        # Calculate monthly values
        receita_mensal = sum(
            r.get("valor_bruto", 0) * (1 - r.get("imposto", 0.05))
            for r in receitas if r.get("tipo") == "mensal" and r.get("ativo", True)
        )

        despesa_fixa_mensal = sum(
            d.get("valor", 0)
            for d in despesas if d.get("tipo") == "fixa" and d.get("ativo", True)
        )

        despesa_variavel_mensal = sum(
            d.get("valor", 0)
            for d in despesas if d.get("tipo") == "variavel" and d.get("ativo", True)
        ) / 3  # Estimate monthly average

        patrimonio_investido = sum(
            i.get("valor_investido", 0) for i in investimentos
        )

        valor_atual_investimentos = sum(
            i.get("quantidade_cotas", 0) * i.get("preco_atual", 0)
            for i in investimentos
        )

        dividendos_mensais = sum(
            i.get("dividendos_recebidos", 0) / 12 for i in investimentos
        )

        saldo_mensal = receita_mensal - despesa_fixa_mensal - despesa_variavel_mensal

        return {
            "receita_mensal_liquida": receita_mensal,
            "despesa_fixa_mensal": despesa_fixa_mensal,
            "despesa_variavel_mensal": despesa_variavel_mensal,
            "despesa_total_mensal": despesa_fixa_mensal + despesa_variavel_mensal,
            "saldo_mensal": saldo_mensal,
            "patrimonio_investido": patrimonio_investido,
            "valor_atual_investimentos": valor_atual_investimentos,
            "dividendos_mensais": dividendos_mensais,
            "investimentos": investimentos,
            "receitas": receitas,
            "despesas": despesas,
            "taxa_poupanca": (saldo_mensal / receita_mensal * 100) if receita_mensal > 0 else 0,
            "reserva_emergencia_meses": patrimonio_investido / (despesa_fixa_mensal + despesa_variavel_mensal) if (despesa_fixa_mensal + despesa_variavel_mensal) > 0 else 0
        }

    def _run_scenario(
        self,
        tipo_cenario: str,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Runs specific scenario simulation"""

        scenario_handlers = {
            TipoCenario.AUMENTAR_INVESTIMENTOS: self._simular_aumento_investimentos,
            TipoCenario.PERDER_EMPREGO: self._simular_perda_emprego,
            TipoCenario.SELIC_MUDANCA: self._simular_mudanca_selic,
            TipoCenario.COMPRAR_IMOVEL: self._simular_compra_imovel,
            TipoCenario.TER_FILHO: self._simular_ter_filho,
            TipoCenario.ATINGIR_META: self._simular_atingir_meta,
            TipoCenario.APOSENTADORIA: self._simular_aposentadoria,
            TipoCenario.CUSTOM: self._simular_custom
        }

        handler = scenario_handlers.get(tipo_cenario, self._simular_custom)
        return handler(parametros, base_data, projecao_meses)

    def _simular_aumento_investimentos(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates increasing investment percentage"""
        percentual_aumento = parametros.get("percentual_aumento", 20) / 100

        saldo_atual = base_data["saldo_mensal"]
        investimento_atual_mensal = saldo_atual * 0.5  # Estimate current investment
        novo_investimento_mensal = investimento_atual_mensal * (1 + percentual_aumento)

        projecao_mensal = []
        patrimonio_acumulado = base_data["valor_atual_investimentos"]
        taxa_mensal = (1 + self.selic_atual) ** (1/12) - 1

        for mes in range(1, projecao_meses + 1):
            # Compound growth with monthly contributions
            patrimonio_acumulado = patrimonio_acumulado * (1 + taxa_mensal) + novo_investimento_mensal

            projecao_mensal.append({
                "mes": mes,
                "patrimonio": round(patrimonio_acumulado, 2),
                "aporte_acumulado": round(novo_investimento_mensal * mes, 2),
                "rendimento_acumulado": round(patrimonio_acumulado - base_data["valor_atual_investimentos"] - (novo_investimento_mensal * mes), 2)
            })

        # Calculate what would happen without increase
        patrimonio_sem_aumento = base_data["valor_atual_investimentos"]
        for mes in range(1, projecao_meses + 1):
            patrimonio_sem_aumento = patrimonio_sem_aumento * (1 + taxa_mensal) + investimento_atual_mensal

        ganho_adicional = patrimonio_acumulado - patrimonio_sem_aumento

        dados_projetados = base_data.copy()
        dados_projetados["valor_atual_investimentos"] = patrimonio_acumulado
        dados_projetados["saldo_mensal"] = saldo_atual - (novo_investimento_mensal - investimento_atual_mensal)

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "investimento_mensal_anterior": round(investimento_atual_mensal, 2),
                "investimento_mensal_novo": round(novo_investimento_mensal, 2),
                "patrimonio_final_estimado": round(patrimonio_acumulado, 2),
                "patrimonio_sem_aumento": round(patrimonio_sem_aumento, 2),
                "ganho_adicional": round(ganho_adicional, 2),
                "percentual_ganho_adicional": round((ganho_adicional / patrimonio_sem_aumento) * 100, 2) if patrimonio_sem_aumento > 0 else 0
            },
            "riscos": [
                {
                    "nivel": "baixo",
                    "descricao": "Reducao da liquidez mensal",
                    "mitigacao": "Mantenha reserva de emergencia antes de aumentar investimentos"
                }
            ]
        }

    def _simular_perda_emprego(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates job loss scenario"""
        despesa_mensal = base_data["despesa_total_mensal"]
        patrimonio = base_data["valor_atual_investimentos"]
        dividendos = base_data["dividendos_mensais"]

        # Calculate how many months the reserve lasts
        despesa_liquida = despesa_mensal - dividendos
        meses_reserva = patrimonio / despesa_liquida if despesa_liquida > 0 else 999

        projecao_mensal = []
        patrimonio_restante = patrimonio

        for mes in range(1, min(int(meses_reserva) + 6, projecao_meses + 1)):
            # Apply small return on remaining investments
            taxa_mensal = (1 + self.selic_atual) ** (1/12) - 1
            patrimonio_restante = max(0, patrimonio_restante * (1 + taxa_mensal) - despesa_liquida)

            projecao_mensal.append({
                "mes": mes,
                "patrimonio_restante": round(patrimonio_restante, 2),
                "gastos_acumulados": round(despesa_liquida * mes, 2),
                "alerta": patrimonio_restante < (despesa_mensal * 3)
            })

            if patrimonio_restante <= 0:
                break

        # Determine risk level
        if meses_reserva >= 12:
            nivel_risco = "baixo"
            classificacao = "Reserva robusta"
        elif meses_reserva >= 6:
            nivel_risco = "moderado"
            classificacao = "Reserva adequada"
        elif meses_reserva >= 3:
            nivel_risco = "alto"
            classificacao = "Reserva minima"
        else:
            nivel_risco = "critico"
            classificacao = "Reserva insuficiente"

        dados_projetados = base_data.copy()
        dados_projetados["receita_mensal_liquida"] = dividendos
        dados_projetados["saldo_mensal"] = dividendos - despesa_mensal

        riscos = [
            {
                "nivel": nivel_risco,
                "descricao": f"Sua reserva dura aproximadamente {int(meses_reserva)} meses",
                "mitigacao": "Considere aumentar a reserva de emergencia para 12 meses de despesas"
            }
        ]

        if meses_reserva < 6:
            riscos.append({
                "nivel": "alto",
                "descricao": "Reserva de emergencia abaixo do recomendado",
                "mitigacao": "Priorize acumular 6-12 meses de despesas em ativos liquidos"
            })

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "meses_reserva": round(meses_reserva, 1),
                "despesa_mensal": round(despesa_mensal, 2),
                "dividendos_mensais": round(dividendos, 2),
                "deficit_mensal": round(despesa_liquida, 2),
                "patrimonio_atual": round(patrimonio, 2),
                "classificacao": classificacao
            },
            "riscos": riscos
        }

    def _simular_mudanca_selic(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates Selic rate change impact"""
        nova_selic = parametros.get("nova_selic", 10) / 100
        selic_anterior = self.selic_atual

        patrimonio = base_data["valor_atual_investimentos"]
        investimentos = base_data.get("investimentos", [])

        # Categorize investments by sensitivity to Selic
        renda_fixa = sum(
            i.get("valor_investido", 0)
            for i in investimentos
            if i.get("tipo") in ["RENDA_FIXA", "TESOURO"]
        )
        renda_variavel = sum(
            i.get("valor_investido", 0)
            for i in investimentos
            if i.get("tipo") in ["ACAO", "FII"]
        )
        cripto = sum(
            i.get("valor_investido", 0)
            for i in investimentos
            if i.get("tipo") == "CRIPTO"
        )

        projecao_mensal = []
        patrimonio_nova_selic = patrimonio
        patrimonio_selic_atual = patrimonio

        taxa_mensal_nova = (1 + nova_selic) ** (1/12) - 1
        taxa_mensal_atual = (1 + selic_anterior) ** (1/12) - 1

        # Estimate impact on variable income (inverse relationship with Selic)
        fator_rv = 1 + (selic_anterior - nova_selic) * 2  # Simple estimate

        for mes in range(1, projecao_meses + 1):
            # Fixed income follows Selic directly
            patrimonio_rf_nova = renda_fixa * ((1 + taxa_mensal_nova) ** mes)
            patrimonio_rf_atual = renda_fixa * ((1 + taxa_mensal_atual) ** mes)

            # Variable income inverse relationship
            patrimonio_rv_nova = renda_variavel * (fator_rv ** (mes / 12))
            patrimonio_rv_atual = renda_variavel * (1.12 ** (mes / 12))  # 12% baseline

            patrimonio_nova_selic = patrimonio_rf_nova + patrimonio_rv_nova + cripto
            patrimonio_selic_atual = patrimonio_rf_atual + patrimonio_rv_atual + cripto

            projecao_mensal.append({
                "mes": mes,
                "patrimonio_cenario": round(patrimonio_nova_selic, 2),
                "patrimonio_base": round(patrimonio_selic_atual, 2),
                "diferenca": round(patrimonio_nova_selic - patrimonio_selic_atual, 2)
            })

        impacto_percentual = ((patrimonio_nova_selic / patrimonio_selic_atual) - 1) * 100 if patrimonio_selic_atual > 0 else 0

        dados_projetados = base_data.copy()
        dados_projetados["valor_atual_investimentos"] = patrimonio_nova_selic

        riscos = []
        if nova_selic > selic_anterior:
            riscos.append({
                "nivel": "moderado",
                "descricao": "Selic mais alta pode desvalorizar acoes e FIIs no curto prazo",
                "mitigacao": "Considere aumentar alocacao em renda fixa pos-fixada"
            })
        else:
            riscos.append({
                "nivel": "baixo",
                "descricao": "Selic mais baixa beneficia renda variavel mas reduz retorno da renda fixa",
                "mitigacao": "Diversifique entre pre e pos-fixado"
            })

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "selic_anterior": round(selic_anterior * 100, 2),
                "selic_nova": round(nova_selic * 100, 2),
                "variacao_selic": round((nova_selic - selic_anterior) * 100, 2),
                "impacto_patrimonio": round(impacto_percentual, 2),
                "patrimonio_estimado_12_meses": round(projecao_mensal[11]["patrimonio_cenario"], 2) if len(projecao_mensal) > 11 else 0,
                "composicao_carteira": {
                    "renda_fixa": round(renda_fixa, 2),
                    "renda_variavel": round(renda_variavel, 2),
                    "cripto": round(cripto, 2)
                }
            },
            "riscos": riscos
        }

    def _simular_compra_imovel(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates property purchase scenario"""
        valor_imovel = parametros.get("valor_imovel", 500000)
        entrada_percentual = parametros.get("entrada_percentual", 20) / 100
        prazo_anos = parametros.get("prazo_anos", 30)

        entrada = valor_imovel * entrada_percentual
        valor_financiado = valor_imovel - entrada
        prazo_meses = prazo_anos * 12

        # Estimate mortgage rate (TR + 9% typical)
        taxa_financiamento_anual = 0.09 + 0.02  # ~11% a.a.
        taxa_mensal = (1 + taxa_financiamento_anual) ** (1/12) - 1

        # Calculate monthly payment (Price table)
        if taxa_mensal > 0:
            parcela = valor_financiado * (taxa_mensal * (1 + taxa_mensal) ** prazo_meses) / ((1 + taxa_mensal) ** prazo_meses - 1)
        else:
            parcela = valor_financiado / prazo_meses

        # Additional costs
        itbi = valor_imovel * 0.03  # 3% typical
        escritura_registro = valor_imovel * 0.02  # ~2%
        custo_total_entrada = entrada + itbi + escritura_registro

        patrimonio = base_data["valor_atual_investimentos"]
        saldo_mensal = base_data["saldo_mensal"]

        # Check if viable
        pode_dar_entrada = patrimonio >= custo_total_entrada
        parcela_cabe = parcela <= saldo_mensal * 0.3  # Max 30% of income

        projecao_mensal = []
        patrimonio_restante = patrimonio - custo_total_entrada if pode_dar_entrada else patrimonio
        saldo_apos_parcela = saldo_mensal - parcela

        taxa_rendimento = (1 + self.selic_atual) ** (1/12) - 1
        divida_restante = valor_financiado

        for mes in range(1, min(projecao_meses, prazo_meses) + 1):
            # Amortization
            juros_mes = divida_restante * taxa_mensal
            amortizacao = parcela - juros_mes
            divida_restante = max(0, divida_restante - amortizacao)

            # Accumulate remaining savings
            if saldo_apos_parcela > 0:
                patrimonio_restante = patrimonio_restante * (1 + taxa_rendimento) + saldo_apos_parcela
            else:
                patrimonio_restante = max(0, patrimonio_restante + saldo_apos_parcela)

            projecao_mensal.append({
                "mes": mes,
                "divida_restante": round(divida_restante, 2),
                "patrimonio_liquido": round(patrimonio_restante - divida_restante + valor_imovel, 2),
                "patrimonio_investimentos": round(patrimonio_restante, 2),
                "parcela": round(parcela, 2)
            })

        dados_projetados = base_data.copy()
        dados_projetados["saldo_mensal"] = saldo_apos_parcela
        dados_projetados["valor_atual_investimentos"] = patrimonio_restante

        riscos = []
        if not pode_dar_entrada:
            riscos.append({
                "nivel": "critico",
                "descricao": f"Patrimonio insuficiente para entrada. Faltam R${custo_total_entrada - patrimonio:,.2f}",
                "mitigacao": "Acumule mais recursos antes de comprar ou considere imovel mais barato"
            })
        if not parcela_cabe:
            riscos.append({
                "nivel": "alto",
                "descricao": f"Parcela (R${parcela:,.2f}) ultrapassa 30% da renda disponivel",
                "mitigacao": "Considere aumentar entrada, prazo maior ou imovel mais barato"
            })
        if saldo_apos_parcela < base_data["despesa_total_mensal"] * 0.2:
            riscos.append({
                "nivel": "moderado",
                "descricao": "Margem muito baixa apos pagamento da parcela",
                "mitigacao": "Mantenha reserva de emergencia robusta antes de financiar"
            })

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "valor_imovel": valor_imovel,
                "entrada": round(entrada, 2),
                "itbi": round(itbi, 2),
                "escritura_registro": round(escritura_registro, 2),
                "custo_total_entrada": round(custo_total_entrada, 2),
                "valor_financiado": round(valor_financiado, 2),
                "parcela_mensal": round(parcela, 2),
                "prazo_meses": prazo_meses,
                "total_pago": round(parcela * prazo_meses, 2),
                "custo_financiamento": round(parcela * prazo_meses - valor_financiado, 2),
                "viavel_entrada": pode_dar_entrada,
                "viavel_parcela": parcela_cabe,
                "comprometimento_renda": round((parcela / base_data["receita_mensal_liquida"]) * 100, 2) if base_data["receita_mensal_liquida"] > 0 else 0
            },
            "riscos": riscos
        }

    def _simular_ter_filho(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates having a child scenario"""
        escola_particular = parametros.get("escola_particular", True)
        plano_saude = parametros.get("plano_saude", True)

        # Estimated monthly costs by age group
        custos_mensais_bebe = {
            "fraldas_higiene": 400,
            "alimentacao": 300,
            "creche": 1500 if escola_particular else 500,
            "plano_saude": 400 if plano_saude else 0,
            "vestuario": 200,
            "outros": 300
        }

        custos_mensais_crianca = {
            "escola": 2500 if escola_particular else 800,
            "alimentacao": 500,
            "plano_saude": 500 if plano_saude else 0,
            "atividades": 600,
            "vestuario": 300,
            "outros": 400
        }

        custos_mensais_adolescente = {
            "escola": 3500 if escola_particular else 1000,
            "alimentacao": 600,
            "plano_saude": 600 if plano_saude else 0,
            "atividades": 800,
            "vestuario": 400,
            "tecnologia": 300,
            "outros": 500
        }

        # Initial costs (enxoval, preparacao)
        custo_inicial = 15000

        projecao_mensal = []
        patrimonio = base_data["valor_atual_investimentos"] - custo_inicial
        saldo_original = base_data["saldo_mensal"]
        taxa_mensal = (1 + self.selic_atual) ** (1/12) - 1

        custo_total_acumulado = custo_inicial

        for mes in range(1, projecao_meses + 1):
            ano = mes // 12

            if ano < 2:
                custo_mes = sum(custos_mensais_bebe.values())
            elif ano < 12:
                custo_mes = sum(custos_mensais_crianca.values())
            else:
                custo_mes = sum(custos_mensais_adolescente.values())

            # Adjust for inflation
            custo_mes_ajustado = custo_mes * ((1 + self.ipca_estimado) ** (ano))
            custo_total_acumulado += custo_mes_ajustado

            novo_saldo = saldo_original - custo_mes_ajustado

            if novo_saldo > 0:
                patrimonio = patrimonio * (1 + taxa_mensal) + novo_saldo * 0.5
            else:
                patrimonio = max(0, patrimonio + novo_saldo)

            projecao_mensal.append({
                "mes": mes,
                "custo_mensal": round(custo_mes_ajustado, 2),
                "patrimonio": round(patrimonio, 2),
                "saldo_apos_custos": round(novo_saldo, 2),
                "custo_acumulado": round(custo_total_acumulado, 2)
            })

        # Calculate total cost until 18 years
        custo_total_18_anos = custo_inicial
        for ano in range(18):
            if ano < 2:
                custo_anual = sum(custos_mensais_bebe.values()) * 12
            elif ano < 12:
                custo_anual = sum(custos_mensais_crianca.values()) * 12
            else:
                custo_anual = sum(custos_mensais_adolescente.values()) * 12
            custo_total_18_anos += custo_anual * ((1 + self.ipca_estimado) ** ano)

        dados_projetados = base_data.copy()
        dados_projetados["despesa_fixa_mensal"] += sum(custos_mensais_bebe.values())
        dados_projetados["saldo_mensal"] = saldo_original - sum(custos_mensais_bebe.values())

        riscos = []
        if dados_projetados["saldo_mensal"] < 0:
            riscos.append({
                "nivel": "alto",
                "descricao": "Custos do filho excedem saldo disponivel",
                "mitigacao": "Aumente renda ou reduza outras despesas antes de planejar"
            })
        if base_data["valor_atual_investimentos"] < custo_total_18_anos * 0.1:
            riscos.append({
                "nivel": "moderado",
                "descricao": "Reserva atual representa menos de 10% do custo total estimado",
                "mitigacao": "Comece a acumular reserva especifica para o filho"
            })

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "custo_inicial": custo_inicial,
                "custo_mensal_bebe": sum(custos_mensais_bebe.values()),
                "custo_mensal_crianca": sum(custos_mensais_crianca.values()),
                "custo_mensal_adolescente": sum(custos_mensais_adolescente.values()),
                "custo_total_18_anos": round(custo_total_18_anos, 2),
                "custo_medio_mensal": round(custo_total_18_anos / 216, 2),
                "impacto_saldo_mensal": round(saldo_original - dados_projetados["saldo_mensal"], 2),
                "opcao_escola": "particular" if escola_particular else "publica",
                "opcao_saude": "plano privado" if plano_saude else "SUS"
            },
            "riscos": riscos
        }

    def _simular_atingir_meta(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates time to reach financial goal"""
        valor_meta = parametros.get("valor_meta", 1000000)

        patrimonio_atual = base_data["valor_atual_investimentos"]
        saldo_mensal = base_data["saldo_mensal"]
        aporte_mensal = saldo_mensal * 0.5  # Assume 50% goes to investments

        taxa_mensal = (1 + self.selic_atual) ** (1/12) - 1

        # Calculate months to reach goal
        if aporte_mensal <= 0 and patrimonio_atual < valor_meta:
            meses_para_meta = float('inf')
        elif patrimonio_atual >= valor_meta:
            meses_para_meta = 0
        else:
            # Use logarithmic formula for compound growth
            if taxa_mensal > 0:
                # PMT * ((1+r)^n - 1) / r + PV * (1+r)^n = FV
                # Solve for n iteratively
                patrimonio = patrimonio_atual
                meses_para_meta = 0
                while patrimonio < valor_meta and meses_para_meta < 600:  # Max 50 years
                    patrimonio = patrimonio * (1 + taxa_mensal) + aporte_mensal
                    meses_para_meta += 1
            else:
                meses_para_meta = (valor_meta - patrimonio_atual) / aporte_mensal if aporte_mensal > 0 else float('inf')

        projecao_mensal = []
        patrimonio = patrimonio_atual
        meta_atingida_mes = None

        for mes in range(1, min(int(meses_para_meta) + 12 if meses_para_meta != float('inf') else projecao_meses + 1, projecao_meses + 1)):
            patrimonio = patrimonio * (1 + taxa_mensal) + aporte_mensal

            if patrimonio >= valor_meta and meta_atingida_mes is None:
                meta_atingida_mes = mes

            projecao_mensal.append({
                "mes": mes,
                "patrimonio": round(patrimonio, 2),
                "meta": valor_meta,
                "progresso": round((patrimonio / valor_meta) * 100, 2),
                "meta_atingida": patrimonio >= valor_meta
            })

        # Calculate alternative scenarios
        cenarios_alternativos = []
        for aumento in [0.1, 0.25, 0.5]:  # 10%, 25%, 50% increase in contributions
            novo_aporte = aporte_mensal * (1 + aumento)
            patrimonio_alt = patrimonio_atual
            meses_alt = 0
            while patrimonio_alt < valor_meta and meses_alt < 600:
                patrimonio_alt = patrimonio_alt * (1 + taxa_mensal) + novo_aporte
                meses_alt += 1

            cenarios_alternativos.append({
                "aumento_aporte": round(aumento * 100),
                "novo_aporte": round(novo_aporte, 2),
                "meses_para_meta": meses_alt,
                "anos_para_meta": round(meses_alt / 12, 1)
            })

        anos_para_meta = meses_para_meta / 12 if meses_para_meta != float('inf') else None
        data_estimada = None
        if meses_para_meta != float('inf'):
            data_estimada = (datetime.now() + timedelta(days=meses_para_meta * 30)).strftime("%Y-%m")

        dados_projetados = base_data.copy()
        dados_projetados["valor_atual_investimentos"] = valor_meta if meses_para_meta <= projecao_meses else patrimonio

        riscos = []
        if meses_para_meta == float('inf'):
            riscos.append({
                "nivel": "critico",
                "descricao": "Meta inatingivel com aportes atuais",
                "mitigacao": "Aumente os aportes mensais ou ajuste a meta"
            })
        elif anos_para_meta and anos_para_meta > 30:
            riscos.append({
                "nivel": "alto",
                "descricao": f"Meta levara {anos_para_meta:.1f} anos - muito longo prazo",
                "mitigacao": "Considere aumentar aportes ou buscar investimentos com maior retorno"
            })

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "valor_meta": valor_meta,
                "patrimonio_atual": round(patrimonio_atual, 2),
                "distancia_meta": round(valor_meta - patrimonio_atual, 2),
                "progresso_atual": round((patrimonio_atual / valor_meta) * 100, 2),
                "aporte_mensal_atual": round(aporte_mensal, 2),
                "meses_para_meta": int(meses_para_meta) if meses_para_meta != float('inf') else None,
                "anos_para_meta": round(anos_para_meta, 1) if anos_para_meta else None,
                "data_estimada": data_estimada,
                "cenarios_alternativos": cenarios_alternativos
            },
            "riscos": riscos
        }

    def _simular_aposentadoria(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Simulates retirement viability"""
        idade_atual = parametros.get("idade_atual", 35)
        idade_aposentadoria = parametros.get("idade_aposentadoria", 60)
        renda_desejada = parametros.get("renda_desejada", base_data["despesa_total_mensal"])
        expectativa_vida = parametros.get("expectativa_vida", 85)

        anos_acumulacao = idade_aposentadoria - idade_atual
        anos_aposentadoria = expectativa_vida - idade_aposentadoria
        meses_acumulacao = anos_acumulacao * 12

        patrimonio_atual = base_data["valor_atual_investimentos"]
        aporte_mensal = base_data["saldo_mensal"] * 0.5

        taxa_mensal_acum = (1 + self.selic_atual) ** (1/12) - 1
        taxa_mensal_apos = (1 + 0.04) ** (1/12) - 1  # 4% real na aposentadoria

        # Project accumulation phase
        patrimonio_aposentadoria = patrimonio_atual
        projecao_mensal = []

        for mes in range(1, meses_acumulacao + 1):
            patrimonio_aposentadoria = patrimonio_aposentadoria * (1 + taxa_mensal_acum) + aporte_mensal

            if mes <= projecao_meses:
                projecao_mensal.append({
                    "mes": mes,
                    "fase": "acumulacao",
                    "patrimonio": round(patrimonio_aposentadoria, 2),
                    "idade": idade_atual + (mes / 12)
                })

        # Calculate if it sustains retirement
        patrimonio_necessario = 0
        renda_ajustada = renda_desejada
        for ano in range(anos_aposentadoria):
            renda_ajustada = renda_desejada * ((1 + self.ipca_estimado) ** ano)
            patrimonio_necessario += renda_ajustada * 12 / ((1 + 0.04) ** ano)

        # 4% withdrawal rule
        renda_segura = patrimonio_aposentadoria * 0.04 / 12

        # Simulate retirement phase
        patrimonio_restante = patrimonio_aposentadoria
        for mes in range(1, anos_aposentadoria * 12 + 1):
            rendimento = patrimonio_restante * taxa_mensal_apos
            saque = renda_desejada * ((1 + self.ipca_estimado) ** ((meses_acumulacao + mes) / 12))
            patrimonio_restante = patrimonio_restante + rendimento - saque

            if meses_acumulacao + mes <= projecao_meses:
                projecao_mensal.append({
                    "mes": meses_acumulacao + mes,
                    "fase": "aposentadoria",
                    "patrimonio": round(max(0, patrimonio_restante), 2),
                    "idade": idade_aposentadoria + (mes / 12)
                })

            if patrimonio_restante <= 0:
                break

        viavel = patrimonio_aposentadoria >= patrimonio_necessario * 0.8
        idade_dinheiro_acaba = None
        if patrimonio_restante <= 0:
            idade_dinheiro_acaba = idade_aposentadoria + (mes / 12)

        dados_projetados = base_data.copy()
        dados_projetados["valor_atual_investimentos"] = patrimonio_aposentadoria

        riscos = []
        if not viavel:
            deficit = patrimonio_necessario - patrimonio_aposentadoria
            riscos.append({
                "nivel": "alto",
                "descricao": f"Patrimonio projetado ficara R${deficit:,.2f} abaixo do necessario",
                "mitigacao": "Aumente aportes, adie aposentadoria ou reduza renda desejada"
            })
        if renda_segura < renda_desejada:
            riscos.append({
                "nivel": "moderado",
                "descricao": f"Renda segura (R${renda_segura:,.2f}) menor que desejada (R${renda_desejada:,.2f})",
                "mitigacao": "Considere fontes de renda complementar na aposentadoria"
            })

        # Calculate required monthly contribution for goal
        aporte_necessario = 0
        if patrimonio_necessario > patrimonio_atual:
            # Simplified calculation
            taxa_anual = self.selic_atual
            n = anos_acumulacao
            fv = patrimonio_necessario
            pv = patrimonio_atual
            if taxa_anual > 0:
                aporte_necessario = (fv - pv * ((1 + taxa_anual) ** n)) / (((1 + taxa_anual) ** n - 1) / taxa_anual) / 12

        return {
            "dados_projetados": dados_projetados,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "idade_atual": idade_atual,
                "idade_aposentadoria": idade_aposentadoria,
                "anos_ate_aposentadoria": anos_acumulacao,
                "expectativa_vida": expectativa_vida,
                "anos_aposentadoria": anos_aposentadoria,
                "patrimonio_atual": round(patrimonio_atual, 2),
                "patrimonio_projetado": round(patrimonio_aposentadoria, 2),
                "patrimonio_necessario": round(patrimonio_necessario, 2),
                "renda_desejada": round(renda_desejada, 2),
                "renda_segura_4pct": round(renda_segura, 2),
                "aporte_atual": round(aporte_mensal, 2),
                "aporte_necessario": round(max(0, aporte_necessario), 2),
                "viavel": viavel,
                "idade_dinheiro_acaba": round(idade_dinheiro_acaba, 1) if idade_dinheiro_acaba else None
            },
            "riscos": riscos
        }

    def _simular_custom(
        self,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Handles custom/unrecognized scenarios"""
        # Return basic projection with current trajectory
        patrimonio = base_data["valor_atual_investimentos"]
        aporte = base_data["saldo_mensal"] * 0.5
        taxa_mensal = (1 + self.selic_atual) ** (1/12) - 1

        projecao_mensal = []
        for mes in range(1, projecao_meses + 1):
            patrimonio = patrimonio * (1 + taxa_mensal) + aporte
            projecao_mensal.append({
                "mes": mes,
                "patrimonio": round(patrimonio, 2)
            })

        return {
            "dados_projetados": base_data,
            "projecao_mensal": projecao_mensal,
            "metricas": {
                "patrimonio_inicial": base_data["valor_atual_investimentos"],
                "patrimonio_final": round(patrimonio, 2),
                "crescimento": round(patrimonio - base_data["valor_atual_investimentos"], 2)
            },
            "riscos": []
        }

    def _calcular_score_saude(self, dados: Dict[str, Any]) -> float:
        """Calculates financial health score (0-100)"""
        score = 50  # Base score

        # Savings rate (max 20 points)
        taxa_poupanca = dados.get("taxa_poupanca", 0)
        if taxa_poupanca >= 30:
            score += 20
        elif taxa_poupanca >= 20:
            score += 15
        elif taxa_poupanca >= 10:
            score += 10
        elif taxa_poupanca > 0:
            score += 5
        else:
            score -= 10

        # Emergency reserve (max 20 points)
        reserva_meses = dados.get("reserva_emergencia_meses", 0)
        if reserva_meses >= 12:
            score += 20
        elif reserva_meses >= 6:
            score += 15
        elif reserva_meses >= 3:
            score += 10
        elif reserva_meses >= 1:
            score += 5
        else:
            score -= 10

        # Debt to income ratio (max 10 points)
        despesas = dados.get("despesa_total_mensal", 0)
        receita = dados.get("receita_mensal_liquida", 1)
        ratio = despesas / receita if receita > 0 else 1
        if ratio <= 0.5:
            score += 10
        elif ratio <= 0.7:
            score += 5
        elif ratio >= 0.9:
            score -= 10

        return max(0, min(100, score))

    def _classificar_score(self, score: float) -> str:
        """Classifies health score"""
        if score >= 80:
            return "Excelente"
        elif score >= 60:
            return "Bom"
        elif score >= 40:
            return "Regular"
        elif score >= 20:
            return "Preocupante"
        else:
            return "Critico"

    def _extract_projection(
        self,
        resultado: Dict[str, Any],
        mes_inicio: int,
        mes_fim: int
    ) -> Dict[str, Any]:
        """Extracts projection summary for a period"""
        projecao = resultado.get("projecao_mensal", [])

        dados_periodo = [p for p in projecao if mes_inicio < p.get("mes", 0) <= mes_fim]

        if not dados_periodo:
            return {
                "patrimonio_inicial": 0,
                "patrimonio_final": 0,
                "variacao": 0,
                "variacao_percentual": 0
            }

        patrimonio_inicial = dados_periodo[0].get("patrimonio", 0)
        patrimonio_final = dados_periodo[-1].get("patrimonio", 0)
        variacao = patrimonio_final - patrimonio_inicial

        return {
            "patrimonio_inicial": patrimonio_inicial,
            "patrimonio_final": patrimonio_final,
            "variacao": round(variacao, 2),
            "variacao_percentual": round((variacao / patrimonio_inicial * 100), 2) if patrimonio_inicial > 0 else 0,
            "meses": len(dados_periodo)
        }

    def _get_ai_analysis(
        self,
        pergunta: str,
        tipo_cenario: str,
        parametros: Dict[str, Any],
        base_data: Dict[str, Any],
        resultado_cenario: Dict[str, Any],
        projecao_meses: int
    ) -> Dict[str, Any]:
        """Gets AI analysis with extended thinking for complex scenarios"""
        if not self.client:
            return self._mock_ai_analysis(tipo_cenario, resultado_cenario)

        # Prepare context for AI
        context = {
            "pergunta_usuario": pergunta,
            "tipo_cenario": tipo_cenario,
            "parametros": parametros,
            "situacao_atual": {
                "receita_mensal": base_data["receita_mensal_liquida"],
                "despesa_mensal": base_data["despesa_total_mensal"],
                "saldo_mensal": base_data["saldo_mensal"],
                "patrimonio": base_data["valor_atual_investimentos"],
                "taxa_poupanca": base_data["taxa_poupanca"],
                "reserva_meses": base_data["reserva_emergencia_meses"]
            },
            "resultado_simulacao": resultado_cenario.get("metricas", {}),
            "riscos_identificados": resultado_cenario.get("riscos", []),
            "periodo_projecao_meses": projecao_meses
        }

        prompt = f"""
        Voce e um consultor financeiro experiente analisando um cenario para um cliente brasileiro.

        PERGUNTA DO CLIENTE: {pergunta}

        CONTEXTO FINANCEIRO:
        {json.dumps(context, indent=2, ensure_ascii=False)}

        Analise profundamente este cenario considerando:
        1. A viabilidade do cenario dada a situacao financeira atual
        2. Os riscos especificos para este perfil
        3. Recomendacoes praticas e actionaveis
        4. Impacto no longo prazo

        Retorne APENAS um JSON valido com:
        {{
            "analise": "Analise detalhada do cenario em 2-3 paragrafos",
            "viabilidade": {{
                "possivel": true/false,
                "confianca": numero de 0 a 1,
                "condicoes": ["lista de condicoes necessarias"]
            }},
            "recomendacoes": [
                {{
                    "prioridade": "alta/media/baixa",
                    "acao": "Descricao da acao recomendada",
                    "impacto": "Impacto esperado",
                    "prazo": "curto/medio/longo"
                }}
            ],
            "alertas": ["Lista de alertas importantes"],
            "oportunidades": ["Lista de oportunidades identificadas"]
        }}
        """

        try:
            # Use extended thinking for complex analysis
            response = self.client.messages.create(
                model="claude-opus-4-20250514",
                max_tokens=16000,
                thinking={
                    "type": "enabled",
                    "budget_tokens": 10000
                },
                messages=[{"role": "user", "content": prompt}]
            )

            # Extract text content from response
            result_text = ""
            for block in response.content:
                if block.type == "text":
                    result_text = block.text
                    break

            return json.loads(result_text)

        except Exception as e:
            print(f"Erro na analise AI: {e}")
            return self._mock_ai_analysis(tipo_cenario, resultado_cenario)

    def _mock_ai_analysis(
        self,
        tipo_cenario: str,
        resultado_cenario: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Returns mock analysis when API is unavailable"""
        riscos = resultado_cenario.get("riscos", [])
        tem_risco_alto = any(r.get("nivel") in ["alto", "critico"] for r in riscos)

        return {
            "analise": f"Analise do cenario {tipo_cenario}. " +
                       "Com base nos dados fornecidos, esta simulacao mostra uma projecao " +
                       "considerando as variaveis economicas atuais. " +
                       "Para uma analise mais detalhada, configure a API Claude.",
            "viabilidade": {
                "possivel": not tem_risco_alto,
                "confianca": 0.7 if not tem_risco_alto else 0.4,
                "condicoes": ["Manter disciplina financeira", "Acompanhar indicadores economicos"]
            },
            "recomendacoes": [
                {
                    "prioridade": "alta",
                    "acao": "Mantenha reserva de emergencia de 6-12 meses",
                    "impacto": "Seguranca financeira em imprevistos",
                    "prazo": "curto"
                },
                {
                    "prioridade": "media",
                    "acao": "Diversifique investimentos entre renda fixa e variavel",
                    "impacto": "Reducao de risco e otimizacao de retornos",
                    "prazo": "medio"
                }
            ],
            "alertas": [r.get("descricao") for r in riscos],
            "oportunidades": ["Aproveite juros altos para renda fixa", "Considere aportes regulares"]
        }

    def compare_scenarios(
        self,
        user_id: int,
        cenarios: List[Dict[str, Any]],
        dados_financeiros: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compares multiple scenarios side by side

        Args:
            user_id: User ID
            cenarios: List of scenarios to compare, each with tipo, parametros, pergunta
            dados_financeiros: User's financial data

        Returns:
            Comparative analysis of all scenarios
        """
        resultados = []

        for cenario in cenarios:
            resultado = self.simulate(
                user_id=user_id,
                pergunta=cenario.get("pergunta", ""),
                tipo_cenario=cenario.get("tipo", TipoCenario.CUSTOM),
                parametros=cenario.get("parametros", {}),
                dados_financeiros=dados_financeiros,
                projecao_meses=cenario.get("projecao_meses", 60)
            )
            resultados.append({
                "cenario": cenario,
                "resultado": resultado
            })

        # Build comparison summary
        comparacao = {
            "cenarios": resultados,
            "resumo_comparativo": self._build_comparison_summary(resultados),
            "melhor_cenario": self._identify_best_scenario(resultados),
            "data_comparacao": datetime.utcnow().isoformat()
        }

        return comparacao

    def _build_comparison_summary(self, resultados: List[Dict]) -> Dict[str, Any]:
        """Builds comparison summary across scenarios"""
        if not resultados:
            return {}

        scores = []
        patrimonios = []
        riscos_totais = []

        for r in resultados:
            resultado = r.get("resultado", {})
            scores.append(resultado.get("impacto_score", {}).get("score_projetado", 0))
            projecao_lp = resultado.get("projecao", {}).get("longo_prazo", {})
            patrimonios.append(projecao_lp.get("patrimonio_final", 0))
            riscos_totais.append(len(resultado.get("riscos", [])))

        return {
            "scores": scores,
            "patrimonios_finais": patrimonios,
            "total_riscos": riscos_totais,
            "melhor_score": max(scores) if scores else 0,
            "melhor_patrimonio": max(patrimonios) if patrimonios else 0,
            "menor_risco": min(riscos_totais) if riscos_totais else 0
        }

    def _identify_best_scenario(self, resultados: List[Dict]) -> Dict[str, Any]:
        """Identifies the best scenario based on multiple criteria"""
        if not resultados:
            return {"indice": -1, "motivo": "Nenhum cenario para comparar"}

        best_score = -1
        best_index = 0

        for i, r in enumerate(resultados):
            resultado = r.get("resultado", {})
            score = resultado.get("impacto_score", {}).get("score_projetado", 0)
            riscos = len(resultado.get("riscos", []))

            # Weighted score: health score - risk penalty
            weighted = score - (riscos * 5)

            if weighted > best_score:
                best_score = weighted
                best_index = i

        return {
            "indice": best_index,
            "cenario": resultados[best_index].get("cenario", {}),
            "score_ponderado": best_score,
            "motivo": "Melhor equilibrio entre saude financeira e riscos"
        }
