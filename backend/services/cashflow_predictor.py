"""
Servico de Predicao de Fluxo de Caixa com IA

Analisa padroes historicos de receitas e despesas para prever
fluxo de caixa futuro e identificar tendencias.
"""

import anthropic
import os
import json
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import statistics


class CashflowPredictor:
    """
    Classe para predicao de fluxo de caixa usando analise estatistica
    e inteligencia artificial (Claude).
    """

    # Meses do ano em portugues para exibicao
    MESES_PT = {
        1: "Janeiro", 2: "Fevereiro", 3: "Marco", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }

    # Categorias de despesas para analise
    CATEGORIAS_DESPESAS = [
        "Transporte", "Moradia", "Alimentacao", "Lazer",
        "Saude", "Educacao", "Poupanca", "Servicos", "Compras", "Outros"
    ]

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

    def _buscar_dados_historicos(self, user_id: int, meses: int = 12) -> Dict[str, Any]:
        """
        Busca dados historicos de receitas e despesas do usuario.
        Retorna dados organizados por mes.
        """
        from models import Receita, Despesa
        from database import db

        hoje = datetime.now()
        data_inicio = hoje - relativedelta(months=meses)

        # Buscar receitas
        receitas = Receita.query.filter(
            Receita.usuario_id == user_id,
            Receita.ativo == True
        ).all()

        # Buscar despesas
        despesas = Despesa.query.filter(
            Despesa.usuario_id == user_id,
            Despesa.ativo == True,
            Despesa.data >= data_inicio
        ).all()

        # Organizar por mes
        dados_por_mes = defaultdict(lambda: {
            "receitas": 0,
            "despesas": 0,
            "despesas_por_categoria": defaultdict(float),
            "despesas_por_tipo": {"fixa": 0, "variavel": 0, "investimento": 0},
            "receitas_detalhes": []
        })

        # Processar receitas (considerando tipo mensal ou unica)
        for r in receitas:
            for mes_offset in range(meses + 1):
                data_mes = hoje - relativedelta(months=mes_offset)
                mes_ano = (data_mes.year, data_mes.month)

                meses_desde_inicio = (data_mes.year - r.data_inicio.year) * 12 + \
                                    (data_mes.month - r.data_inicio.month)

                if r.tipo == 'unica':
                    if r.data_inicio.month == data_mes.month and r.data_inicio.year == data_mes.year:
                        valor_liquido = r.valor_bruto * (1 - r.imposto)
                        dados_por_mes[mes_ano]["receitas"] += valor_liquido
                        dados_por_mes[mes_ano]["receitas_detalhes"].append({
                            "descricao": r.descricao,
                            "valor": valor_liquido,
                            "tipo": "unica"
                        })
                else:  # mensal
                    if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                        valor_liquido = r.valor_bruto * (1 - r.imposto)
                        dados_por_mes[mes_ano]["receitas"] += valor_liquido
                        dados_por_mes[mes_ano]["receitas_detalhes"].append({
                            "descricao": r.descricao,
                            "valor": valor_liquido,
                            "tipo": "mensal"
                        })

        # Processar despesas
        for d in despesas:
            mes_ano = (d.data.year, d.data.month)
            dados_por_mes[mes_ano]["despesas"] += d.valor
            dados_por_mes[mes_ano]["despesas_por_categoria"][d.categoria] += d.valor
            dados_por_mes[mes_ano]["despesas_por_tipo"][d.tipo] += d.valor

        return dict(dados_por_mes)

    def _calcular_estatisticas(self, valores: List[float]) -> Dict[str, float]:
        """Calcula estatisticas basicas de uma lista de valores."""
        if not valores:
            return {"media": 0, "mediana": 0, "desvio": 0, "min": 0, "max": 0}

        return {
            "media": statistics.mean(valores),
            "mediana": statistics.median(valores),
            "desvio": statistics.stdev(valores) if len(valores) > 1 else 0,
            "min": min(valores),
            "max": max(valores)
        }

    def _calcular_tendencia(self, valores: List[float]) -> Dict[str, Any]:
        """
        Calcula tendencia usando regressao linear simples.
        Retorna inclinacao e direcao.
        """
        if len(valores) < 2:
            return {"inclinacao": 0, "direcao": "estavel", "fator": 1.0}

        n = len(valores)
        x_medio = (n - 1) / 2
        y_medio = sum(valores) / n

        numerador = sum((i - x_medio) * (valores[i] - y_medio) for i in range(n))
        denominador = sum((i - x_medio) ** 2 for i in range(n))

        if denominador == 0:
            inclinacao = 0
        else:
            inclinacao = numerador / denominador

        # Determinar direcao
        if inclinacao > 0.05 * y_medio:
            direcao = "crescente"
            fator = 1 + (inclinacao / y_medio) if y_medio > 0 else 1.0
        elif inclinacao < -0.05 * y_medio:
            direcao = "decrescente"
            fator = 1 + (inclinacao / y_medio) if y_medio > 0 else 1.0
        else:
            direcao = "estavel"
            fator = 1.0

        return {
            "inclinacao": inclinacao,
            "direcao": direcao,
            "fator": min(max(fator, 0.7), 1.3)  # Limitar fator entre 70% e 130%
        }

    def _detectar_sazonalidade(self, dados_por_mes: Dict[Tuple[int, int], Dict]) -> Dict[str, Any]:
        """
        Detecta padroes sazonais nos dados.
        Identifica meses com despesas/receitas acima ou abaixo da media.
        """
        # Agrupar dados por mes do ano (ignorando o ano)
        dados_por_mes_ano = defaultdict(lambda: {"receitas": [], "despesas": []})

        for (ano, mes), dados in dados_por_mes.items():
            dados_por_mes_ano[mes]["receitas"].append(dados["receitas"])
            dados_por_mes_ano[mes]["despesas"].append(dados["despesas"])

        # Calcular media geral
        todas_receitas = [d["receitas"] for d in dados_por_mes.values()]
        todas_despesas = [d["despesas"] for d in dados_por_mes.values()]

        media_receitas = statistics.mean(todas_receitas) if todas_receitas else 0
        media_despesas = statistics.mean(todas_despesas) if todas_despesas else 0

        # Identificar meses atipicos
        meses_alta_despesa = []
        meses_baixa_despesa = []
        meses_alta_receita = []
        meses_baixa_receita = []

        fatores_sazonais = {}

        for mes in range(1, 13):
            if mes in dados_por_mes_ano:
                media_mes_receitas = statistics.mean(dados_por_mes_ano[mes]["receitas"]) if dados_por_mes_ano[mes]["receitas"] else 0
                media_mes_despesas = statistics.mean(dados_por_mes_ano[mes]["despesas"]) if dados_por_mes_ano[mes]["despesas"] else 0

                fator_receita = media_mes_receitas / media_receitas if media_receitas > 0 else 1
                fator_despesa = media_mes_despesas / media_despesas if media_despesas > 0 else 1

                fatores_sazonais[mes] = {
                    "fator_receita": round(fator_receita, 2),
                    "fator_despesa": round(fator_despesa, 2),
                    "nome_mes": self.MESES_PT[mes]
                }

                # Identificar meses criticos (20% acima/abaixo da media)
                if fator_despesa > 1.2:
                    meses_alta_despesa.append(self.MESES_PT[mes])
                elif fator_despesa < 0.8:
                    meses_baixa_despesa.append(self.MESES_PT[mes])

                if fator_receita > 1.2:
                    meses_alta_receita.append(self.MESES_PT[mes])
                elif fator_receita < 0.8:
                    meses_baixa_receita.append(self.MESES_PT[mes])

        return {
            "fatores_sazonais": fatores_sazonais,
            "meses_alta_despesa": meses_alta_despesa,
            "meses_baixa_despesa": meses_baixa_despesa,
            "meses_alta_receita": meses_alta_receita,
            "meses_baixa_receita": meses_baixa_receita,
            "tem_sazonalidade": len(meses_alta_despesa) > 0 or len(meses_alta_receita) > 0
        }

    def _identificar_padroes_recorrentes(self, dados_por_mes: Dict) -> Dict[str, Any]:
        """
        Identifica padroes recorrentes nas despesas e receitas.
        """
        # Analisar categorias de despesas
        categorias_recorrentes = defaultdict(list)
        tipos_despesas = defaultdict(list)

        for (ano, mes), dados in dados_por_mes.items():
            for categoria, valor in dados["despesas_por_categoria"].items():
                categorias_recorrentes[categoria].append(valor)

            for tipo, valor in dados["despesas_por_tipo"].items():
                tipos_despesas[tipo].append(valor)

        # Calcular media e consistencia por categoria
        analise_categorias = {}
        for categoria, valores in categorias_recorrentes.items():
            if valores:
                media = statistics.mean(valores)
                if len(valores) > 1:
                    cv = statistics.stdev(valores) / media if media > 0 else 0
                else:
                    cv = 0

                # Classificar consistencia
                if cv < 0.2:
                    consistencia = "muito_consistente"
                elif cv < 0.5:
                    consistencia = "consistente"
                else:
                    consistencia = "variavel"

                analise_categorias[categoria] = {
                    "media_mensal": round(media, 2),
                    "consistencia": consistencia,
                    "coeficiente_variacao": round(cv, 2),
                    "ocorrencias": len([v for v in valores if v > 0])
                }

        # Analisar proporcao despesas fixas vs variaveis
        total_fixas = sum(tipos_despesas["fixa"])
        total_variaveis = sum(tipos_despesas["variavel"])
        total_investimentos = sum(tipos_despesas["investimento"])
        total = total_fixas + total_variaveis + total_investimentos

        proporcao_tipos = {
            "fixa": round(total_fixas / total * 100, 1) if total > 0 else 0,
            "variavel": round(total_variaveis / total * 100, 1) if total > 0 else 0,
            "investimento": round(total_investimentos / total * 100, 1) if total > 0 else 0
        }

        return {
            "categorias": analise_categorias,
            "proporcao_tipos_despesa": proporcao_tipos,
            "categoria_maior_gasto": max(analise_categorias.items(),
                                        key=lambda x: x[1]["media_mensal"])[0] if analise_categorias else None
        }

    def _gerar_predicao_mes(self, dados_por_mes: Dict, mes_futuro: int, ano_futuro: int,
                            tendencia_receitas: Dict, tendencia_despesas: Dict,
                            sazonalidade: Dict) -> Dict[str, Any]:
        """
        Gera predicao para um mes especifico.
        """
        # Buscar dados de meses anteriores para base
        valores_receitas = [d["receitas"] for d in dados_por_mes.values()]
        valores_despesas = [d["despesas"] for d in dados_por_mes.values()]

        media_receitas = statistics.mean(valores_receitas) if valores_receitas else 0
        media_despesas = statistics.mean(valores_despesas) if valores_despesas else 0

        # Aplicar tendencia
        receita_prevista = media_receitas * tendencia_receitas["fator"]
        despesa_prevista = media_despesas * tendencia_despesas["fator"]

        # Aplicar sazonalidade
        if mes_futuro in sazonalidade["fatores_sazonais"]:
            fator_sazonal = sazonalidade["fatores_sazonais"][mes_futuro]
            receita_prevista *= fator_sazonal["fator_receita"]
            despesa_prevista *= fator_sazonal["fator_despesa"]

        saldo_previsto = receita_prevista - despesa_prevista

        # Calcular nivel de confianca baseado na quantidade de dados e variabilidade
        desvio_receitas = statistics.stdev(valores_receitas) if len(valores_receitas) > 1 else media_receitas * 0.2
        desvio_despesas = statistics.stdev(valores_despesas) if len(valores_despesas) > 1 else media_despesas * 0.2

        cv_receitas = desvio_receitas / media_receitas if media_receitas > 0 else 0.5
        cv_despesas = desvio_despesas / media_despesas if media_despesas > 0 else 0.5

        # Confianca baseada em dados disponiveis e variabilidade
        qtd_meses = len(valores_receitas)
        fator_quantidade = min(qtd_meses / 12, 1)  # Maximo de 1 para 12+ meses
        fator_variabilidade = 1 - (cv_receitas + cv_despesas) / 2

        confianca = round(fator_quantidade * fator_variabilidade * 100, 1)
        confianca = max(min(confianca, 95), 30)  # Entre 30% e 95%

        return {
            "mes": mes_futuro,
            "ano": ano_futuro,
            "nome_mes": self.MESES_PT[mes_futuro],
            "receita_prevista": round(receita_prevista, 2),
            "despesa_prevista": round(despesa_prevista, 2),
            "saldo_previsto": round(saldo_previsto, 2),
            "confianca": confianca,
            "intervalo_receita": {
                "min": round(receita_prevista - desvio_receitas, 2),
                "max": round(receita_prevista + desvio_receitas, 2)
            },
            "intervalo_despesa": {
                "min": round(despesa_prevista - desvio_despesas, 2),
                "max": round(despesa_prevista + desvio_despesas, 2)
            }
        }

    def _gerar_insights_ia(self, dados_analise: Dict[str, Any]) -> Dict[str, Any]:
        """
        Usa Claude para gerar insights inteligentes sobre os dados financeiros.
        """
        if not self.client:
            return self._insights_mock(dados_analise)

        prompt = f"""
        Voce e um consultor financeiro experiente analisando o fluxo de caixa de um cliente.

        Dados da analise:
        {json.dumps(dados_analise, indent=2, ensure_ascii=False)}

        Com base nesses dados, forneca insights em portugues brasileiro.

        Retorne APENAS um JSON valido com a seguinte estrutura:
        {{
            "resumo_geral": "Um paragrafo resumindo a situacao financeira",
            "pontos_positivos": ["lista de pontos positivos"],
            "pontos_atencao": ["lista de pontos que precisam de atencao"],
            "recomendacoes": [
                {{
                    "titulo": "Titulo da recomendacao",
                    "descricao": "Descricao detalhada",
                    "prioridade": "alta/media/baixa",
                    "impacto_estimado": "descricao do impacto"
                }}
            ],
            "previsao_proximos_meses": "Analise textual das previsoes",
            "alertas_importantes": ["alertas criticos se houver"]
        }}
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
            print(f"Erro ao gerar insights com IA: {e}")
            return self._insights_mock(dados_analise)

    def _insights_mock(self, dados_analise: Dict[str, Any]) -> Dict[str, Any]:
        """Retorna insights mock quando a API nao esta disponivel."""
        saldo_medio = dados_analise.get("estatisticas_receitas", {}).get("media", 0) - \
                     dados_analise.get("estatisticas_despesas", {}).get("media", 0)

        status = "positivo" if saldo_medio > 0 else "negativo"

        return {
            "resumo_geral": f"Seu fluxo de caixa apresenta saldo {status}. "
                           f"Configure a API Claude para analises mais detalhadas.",
            "pontos_positivos": [
                "Acompanhamento regular de receitas e despesas",
                "Dados historicos disponiveis para analise"
            ],
            "pontos_atencao": [
                "Configure a API Claude para insights personalizados"
            ],
            "recomendacoes": [
                {
                    "titulo": "Ativar IA para analises",
                    "descricao": "Configure sua chave da API Anthropic para obter insights personalizados",
                    "prioridade": "alta",
                    "impacto_estimado": "Melhores decisoes financeiras"
                }
            ],
            "previsao_proximos_meses": "Previsoes basicas disponiveis. Ative a IA para analises mais precisas.",
            "alertas_importantes": []
        }

    def prever_proximo_mes(self, user_id: int) -> Dict[str, Any]:
        """
        Preve receitas e despesas para o proximo mes.

        Args:
            user_id: ID do usuario

        Returns:
            Dicionario com previsoes detalhadas
        """
        dados_por_mes = self._buscar_dados_historicos(user_id, meses=12)

        if not dados_por_mes:
            return {
                "sucesso": False,
                "erro": "Dados historicos insuficientes para previsao",
                "previsao": None
            }

        # Calcular estatisticas e tendencias
        valores_receitas = [d["receitas"] for d in dados_por_mes.values()]
        valores_despesas = [d["despesas"] for d in dados_por_mes.values()]

        tendencia_receitas = self._calcular_tendencia(valores_receitas)
        tendencia_despesas = self._calcular_tendencia(valores_despesas)
        sazonalidade = self._detectar_sazonalidade(dados_por_mes)

        # Calcular proximo mes
        hoje = datetime.now()
        proximo_mes = hoje + relativedelta(months=1)

        previsao = self._gerar_predicao_mes(
            dados_por_mes,
            proximo_mes.month,
            proximo_mes.year,
            tendencia_receitas,
            tendencia_despesas,
            sazonalidade
        )

        # Adicionar detalhes por categoria (baseado na media)
        padroes = self._identificar_padroes_recorrentes(dados_por_mes)
        previsao["despesas_por_categoria"] = {
            cat: round(dados["media_mensal"], 2)
            for cat, dados in padroes["categorias"].items()
        }

        # Gerar insights com IA
        dados_para_ia = {
            "previsao_proximo_mes": previsao,
            "tendencia_receitas": tendencia_receitas["direcao"],
            "tendencia_despesas": tendencia_despesas["direcao"],
            "meses_criticos": sazonalidade.get("meses_alta_despesa", [])
        }

        insights = self._gerar_insights_ia(dados_para_ia)

        return {
            "sucesso": True,
            "previsao": previsao,
            "tendencias": {
                "receitas": tendencia_receitas,
                "despesas": tendencia_despesas
            },
            "insights": insights
        }

    def prever_trimestre(self, user_id: int) -> Dict[str, Any]:
        """
        Preve receitas e despesas para os proximos 3 meses.

        Args:
            user_id: ID do usuario

        Returns:
            Dicionario com previsoes para 3 meses
        """
        dados_por_mes = self._buscar_dados_historicos(user_id, meses=12)

        if not dados_por_mes:
            return {
                "sucesso": False,
                "erro": "Dados historicos insuficientes para previsao",
                "previsoes": []
            }

        # Calcular estatisticas e tendencias
        valores_receitas = [d["receitas"] for d in dados_por_mes.values()]
        valores_despesas = [d["despesas"] for d in dados_por_mes.values()]

        tendencia_receitas = self._calcular_tendencia(valores_receitas)
        tendencia_despesas = self._calcular_tendencia(valores_despesas)
        sazonalidade = self._detectar_sazonalidade(dados_por_mes)

        # Gerar previsoes para os proximos 3 meses
        previsoes = []
        hoje = datetime.now()

        for i in range(1, 4):
            data_futura = hoje + relativedelta(months=i)
            previsao = self._gerar_predicao_mes(
                dados_por_mes,
                data_futura.month,
                data_futura.year,
                tendencia_receitas,
                tendencia_despesas,
                sazonalidade
            )
            previsoes.append(previsao)

        # Calcular totais do trimestre
        total_receitas = sum(p["receita_prevista"] for p in previsoes)
        total_despesas = sum(p["despesa_prevista"] for p in previsoes)
        saldo_trimestre = total_receitas - total_despesas
        confianca_media = sum(p["confianca"] for p in previsoes) / len(previsoes)

        # Gerar insights com IA
        dados_para_ia = {
            "previsoes_trimestre": previsoes,
            "total_receitas_trimestre": total_receitas,
            "total_despesas_trimestre": total_despesas,
            "saldo_trimestre": saldo_trimestre,
            "tendencia_receitas": tendencia_receitas["direcao"],
            "tendencia_despesas": tendencia_despesas["direcao"],
            "sazonalidade": sazonalidade
        }

        insights = self._gerar_insights_ia(dados_para_ia)

        return {
            "sucesso": True,
            "previsoes": previsoes,
            "resumo_trimestre": {
                "total_receitas_previstas": round(total_receitas, 2),
                "total_despesas_previstas": round(total_despesas, 2),
                "saldo_previsto": round(saldo_trimestre, 2),
                "confianca_media": round(confianca_media, 1)
            },
            "tendencias": {
                "receitas": tendencia_receitas,
                "despesas": tendencia_despesas
            },
            "insights": insights
        }

    def prever_semestre(self, user_id: int) -> Dict[str, Any]:
        """
        Preve receitas e despesas para os proximos 6 meses.

        Args:
            user_id: ID do usuario

        Returns:
            Dicionario com previsoes para 6 meses
        """
        dados_por_mes = self._buscar_dados_historicos(user_id, meses=12)

        if not dados_por_mes:
            return {
                "sucesso": False,
                "erro": "Dados historicos insuficientes para previsao",
                "previsoes": []
            }

        # Calcular estatisticas e tendencias
        valores_receitas = [d["receitas"] for d in dados_por_mes.values()]
        valores_despesas = [d["despesas"] for d in dados_por_mes.values()]

        tendencia_receitas = self._calcular_tendencia(valores_receitas)
        tendencia_despesas = self._calcular_tendencia(valores_despesas)
        sazonalidade = self._detectar_sazonalidade(dados_por_mes)

        # Gerar previsoes para os proximos 6 meses
        previsoes = []
        hoje = datetime.now()

        for i in range(1, 7):
            data_futura = hoje + relativedelta(months=i)
            previsao = self._gerar_predicao_mes(
                dados_por_mes,
                data_futura.month,
                data_futura.year,
                tendencia_receitas,
                tendencia_despesas,
                sazonalidade
            )
            previsoes.append(previsao)

        # Calcular totais do semestre
        total_receitas = sum(p["receita_prevista"] for p in previsoes)
        total_despesas = sum(p["despesa_prevista"] for p in previsoes)
        saldo_semestre = total_receitas - total_despesas
        confianca_media = sum(p["confianca"] for p in previsoes) / len(previsoes)

        return {
            "sucesso": True,
            "previsoes": previsoes,
            "resumo_semestre": {
                "total_receitas_previstas": round(total_receitas, 2),
                "total_despesas_previstas": round(total_despesas, 2),
                "saldo_previsto": round(saldo_semestre, 2),
                "confianca_media": round(confianca_media, 1)
            },
            "tendencias": {
                "receitas": tendencia_receitas,
                "despesas": tendencia_despesas
            }
        }

    def identificar_padroes(self, user_id: int) -> Dict[str, Any]:
        """
        Identifica padroes de gastos e receitas do usuario.

        Args:
            user_id: ID do usuario

        Returns:
            Dicionario com padroes identificados
        """
        dados_por_mes = self._buscar_dados_historicos(user_id, meses=12)

        if not dados_por_mes:
            return {
                "sucesso": False,
                "erro": "Dados historicos insuficientes",
                "padroes": None
            }

        # Calcular estatisticas
        valores_receitas = [d["receitas"] for d in dados_por_mes.values()]
        valores_despesas = [d["despesas"] for d in dados_por_mes.values()]

        estatisticas_receitas = self._calcular_estatisticas(valores_receitas)
        estatisticas_despesas = self._calcular_estatisticas(valores_despesas)

        # Identificar padroes
        padroes_recorrentes = self._identificar_padroes_recorrentes(dados_por_mes)
        sazonalidade = self._detectar_sazonalidade(dados_por_mes)
        tendencia_receitas = self._calcular_tendencia(valores_receitas)
        tendencia_despesas = self._calcular_tendencia(valores_despesas)

        # Identificar gastos acima da media
        gastos_excessivos = []
        for cat, dados in padroes_recorrentes["categorias"].items():
            if dados["media_mensal"] > estatisticas_despesas["media"] * 0.3:
                gastos_excessivos.append({
                    "categoria": cat,
                    "valor_medio": dados["media_mensal"],
                    "percentual_total": round(dados["media_mensal"] / estatisticas_despesas["media"] * 100, 1)
                })

        gastos_excessivos.sort(key=lambda x: x["valor_medio"], reverse=True)

        # Gerar insights com IA
        dados_para_ia = {
            "estatisticas_receitas": estatisticas_receitas,
            "estatisticas_despesas": estatisticas_despesas,
            "padroes_categorias": padroes_recorrentes["categorias"],
            "sazonalidade": sazonalidade,
            "tendencias": {
                "receitas": tendencia_receitas["direcao"],
                "despesas": tendencia_despesas["direcao"]
            },
            "gastos_excessivos": gastos_excessivos
        }

        insights = self._gerar_insights_ia(dados_para_ia)

        return {
            "sucesso": True,
            "estatisticas": {
                "receitas": estatisticas_receitas,
                "despesas": estatisticas_despesas
            },
            "padroes": {
                "categorias": padroes_recorrentes["categorias"],
                "proporcao_tipos": padroes_recorrentes["proporcao_tipos_despesa"],
                "categoria_maior_gasto": padroes_recorrentes["categoria_maior_gasto"]
            },
            "sazonalidade": sazonalidade,
            "tendencias": {
                "receitas": tendencia_receitas,
                "despesas": tendencia_despesas
            },
            "gastos_excessivos": gastos_excessivos[:5],  # Top 5
            "insights": insights
        }

    def alertar_meses_criticos(self, user_id: int) -> Dict[str, Any]:
        """
        Identifica e alerta sobre meses criticos no fluxo de caixa.

        Args:
            user_id: ID do usuario

        Returns:
            Dicionario com alertas de meses criticos
        """
        dados_por_mes = self._buscar_dados_historicos(user_id, meses=12)

        if not dados_por_mes:
            return {
                "sucesso": False,
                "erro": "Dados historicos insuficientes",
                "alertas": []
            }

        # Detectar sazonalidade
        sazonalidade = self._detectar_sazonalidade(dados_por_mes)

        # Gerar previsoes para os proximos 6 meses
        previsao_semestre = self.prever_semestre(user_id)

        alertas = []
        recomendacoes_preparacao = []

        if previsao_semestre["sucesso"]:
            for previsao in previsao_semestre["previsoes"]:
                # Verificar saldo negativo
                if previsao["saldo_previsto"] < 0:
                    alertas.append({
                        "tipo": "saldo_negativo",
                        "severidade": "alta",
                        "mes": previsao["nome_mes"],
                        "ano": previsao["ano"],
                        "valor": previsao["saldo_previsto"],
                        "mensagem": f"Previsao de saldo negativo em {previsao['nome_mes']} de {previsao['ano']}: "
                                   f"R$ {previsao['saldo_previsto']:,.2f}",
                        "confianca": previsao["confianca"]
                    })

                    recomendacoes_preparacao.append({
                        "mes": previsao["nome_mes"],
                        "recomendacao": f"Crie uma reserva de R$ {abs(previsao['saldo_previsto']):,.2f} "
                                       f"para cobrir o deficit previsto"
                    })

                # Verificar despesas acima da media sazonal
                mes_num = previsao["mes"]
                if mes_num in sazonalidade["fatores_sazonais"]:
                    fator = sazonalidade["fatores_sazonais"][mes_num]["fator_despesa"]
                    if fator > 1.3:
                        alertas.append({
                            "tipo": "alta_despesa_sazonal",
                            "severidade": "media",
                            "mes": previsao["nome_mes"],
                            "ano": previsao["ano"],
                            "fator": fator,
                            "mensagem": f"{previsao['nome_mes']} historicamente tem despesas "
                                       f"{int((fator - 1) * 100)}% acima da media",
                            "confianca": previsao["confianca"]
                        })

        # Adicionar alertas de sazonalidade
        for mes in sazonalidade.get("meses_alta_despesa", []):
            alertas.append({
                "tipo": "sazonalidade",
                "severidade": "media",
                "mes": mes,
                "mensagem": f"{mes} e historicamente um mes de despesas elevadas. "
                           f"Planeje-se com antecedencia."
            })

        # Gerar recomendacoes com IA
        dados_para_ia = {
            "alertas": alertas,
            "sazonalidade": sazonalidade,
            "previsoes": previsao_semestre.get("previsoes", [])
        }

        insights = self._gerar_insights_ia(dados_para_ia)

        # Ordenar alertas por severidade
        ordem_severidade = {"alta": 0, "media": 1, "baixa": 2}
        alertas.sort(key=lambda x: ordem_severidade.get(x.get("severidade", "baixa"), 2))

        return {
            "sucesso": True,
            "total_alertas": len(alertas),
            "alertas": alertas,
            "meses_alta_despesa": sazonalidade.get("meses_alta_despesa", []),
            "meses_baixa_receita": sazonalidade.get("meses_baixa_receita", []),
            "recomendacoes_preparacao": recomendacoes_preparacao,
            "insights": insights
        }

    def salvar_predicao(self, user_id: int, previsao: Dict[str, Any]) -> Optional[int]:
        """
        Salva uma predicao no banco de dados.

        Args:
            user_id: ID do usuario
            previsao: Dados da previsao

        Returns:
            ID da predicao salva ou None se falhar
        """
        from models import CashflowPrediction
        from database import db

        try:
            prediction = CashflowPrediction(
                user_id=user_id,
                mes_referencia=previsao["mes"],
                ano_referencia=previsao["ano"],
                receita_prevista=previsao["receita_prevista"],
                despesa_prevista=previsao["despesa_prevista"],
                saldo_previsto=previsao["saldo_previsto"],
                confianca=previsao["confianca"],
                detalhes=json.dumps(previsao, ensure_ascii=False)
            )

            db.session.add(prediction)
            db.session.commit()

            return prediction.id
        except Exception as e:
            print(f"Erro ao salvar predicao: {e}")
            db.session.rollback()
            return None
