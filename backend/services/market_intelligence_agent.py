"""
Market Intelligence Agent
Agente autonomo de inteligencia de mercado que monitora carteiras,
detecta movimentos significativos e gera alertas com recomendacoes de IA.
"""

import anthropic
import os
import json
import threading
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from .investment_analyzer import InvestmentAnalyzer


class MarketIntelligenceAgent:
    """
    Agente de inteligencia de mercado autonomo.
    Monitora carteiras, detecta anomalias e gera alertas com IA.
    """

    # Limiar para variacao significativa (5%)
    VARIACAO_SIGNIFICATIVA = 5.0

    # Benchmarks brasileiros
    BENCHMARKS = {
        "IBOV": "^BVSP",    # Indice Bovespa
        "CDI": None,         # Taxa CDI (calculada separadamente)
        "IFIX": "IFIX.SA"   # Indice de Fundos Imobiliarios
    }

    # Taxa CDI anual aproximada (atualizar periodicamente)
    CDI_ANUAL = 11.25

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

        self.analyzer = InvestmentAnalyzer()
        self._monitoring_threads: Dict[int, threading.Thread] = {}
        self._stop_flags: Dict[int, threading.Event] = {}

    def monitorar_carteira(self, user_id: int, db_session=None) -> Dict[str, Any]:
        """
        Monitora a carteira de um usuario e detecta movimentos significativos.

        Args:
            user_id: ID do usuario
            db_session: Sessao do banco de dados (opcional, para uso interno)

        Returns:
            Dict com alertas gerados e status do monitoramento
        """
        from models import Investimento, MarketAlert, MonitoringStatus
        from database import db

        session = db_session or db.session

        # Buscar investimentos do usuario
        investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

        if not investimentos:
            return {
                "status": "sem_investimentos",
                "alertas_gerados": 0,
                "message": "Nenhum investimento encontrado na carteira"
            }

        alertas_gerados = []
        total_variacao_positiva = 0
        total_variacao_negativa = 0
        ativos_monitorados = 0

        for investimento in investimentos:
            try:
                # Buscar cotacao atual
                cotacao = self.analyzer.buscar_cotacao(investimento.ticker)
                preco_atual = cotacao.get('preco', 0)
                variacao = cotacao.get('variacao', 0)

                if preco_atual <= 0:
                    continue

                ativos_monitorados += 1
                preco_anterior = investimento.preco_atual

                # Calcular variacao real se tivermos preco anterior
                if preco_anterior and preco_anterior > 0:
                    variacao_calculada = ((preco_atual - preco_anterior) / preco_anterior) * 100
                else:
                    variacao_calculada = variacao

                # Atualizar preco atual no investimento
                investimento.preco_atual = preco_atual

                # Verificar se variacao e significativa
                if abs(variacao_calculada) >= self.VARIACAO_SIGNIFICATIVA:
                    alerta = self._criar_alerta_variacao(
                        user_id=user_id,
                        investimento=investimento,
                        variacao=variacao_calculada,
                        preco_atual=preco_atual,
                        preco_anterior=preco_anterior,
                        cotacao=cotacao
                    )
                    if alerta:
                        session.add(alerta)
                        alertas_gerados.append(alerta.to_dict())

                # Contabilizar variacoes
                if variacao_calculada > 0:
                    total_variacao_positiva += variacao_calculada
                else:
                    total_variacao_negativa += abs(variacao_calculada)

            except Exception as e:
                print(f"Erro ao monitorar {investimento.ticker}: {e}")
                continue

        # Atualizar status de monitoramento
        status = MonitoringStatus.query.filter_by(user_id=user_id).first()
        if status:
            status.last_check = datetime.utcnow()
            status.next_check = datetime.utcnow() + timedelta(minutes=status.interval_minutes)
            status.alerts_generated += len(alertas_gerados)

        try:
            session.commit()
        except Exception as e:
            session.rollback()
            print(f"Erro ao salvar monitoramento: {e}")

        return {
            "status": "sucesso",
            "ativos_monitorados": ativos_monitorados,
            "alertas_gerados": len(alertas_gerados),
            "alertas": alertas_gerados,
            "total_variacao_positiva": round(total_variacao_positiva, 2),
            "total_variacao_negativa": round(total_variacao_negativa, 2),
            "ultima_verificacao": datetime.utcnow().isoformat()
        }

    def _criar_alerta_variacao(
        self,
        user_id: int,
        investimento,
        variacao: float,
        preco_atual: float,
        preco_anterior: float,
        cotacao: Dict[str, Any]
    ):
        """Cria alerta para variacao significativa"""
        from models import MarketAlert

        # Determinar tipo de alerta
        if variacao > 0:
            tipo = "alta"
            titulo = f"Alta significativa: {investimento.ticker} +{variacao:.2f}%"
        else:
            tipo = "queda"
            titulo = f"Queda significativa: {investimento.ticker} {variacao:.2f}%"

        # Gerar mensagem descritiva
        mensagem = self._gerar_mensagem_variacao(
            investimento=investimento,
            variacao=variacao,
            preco_atual=preco_atual,
            preco_anterior=preco_anterior,
            cotacao=cotacao
        )

        # Gerar recomendacao com IA
        recomendacao = self.gerar_alerta(investimento, variacao, cotacao)

        # Definir prioridade baseada na magnitude da variacao
        if abs(variacao) >= 10:
            prioridade = 3  # Alta
        elif abs(variacao) >= 7:
            prioridade = 2  # Media
        else:
            prioridade = 1  # Baixa

        return MarketAlert(
            user_id=user_id,
            investimento_id=investimento.id,
            tipo=tipo,
            ticker=investimento.ticker,
            titulo=titulo,
            mensagem=mensagem,
            variacao_percentual=round(variacao, 2),
            preco_atual=preco_atual,
            preco_anterior=preco_anterior,
            recomendacao_ia=recomendacao,
            dados_adicionais=json.dumps({
                "volume": cotacao.get('volume'),
                "maxima": cotacao.get('maxima'),
                "minima": cotacao.get('minima'),
                "abertura": cotacao.get('abertura'),
                "setor": cotacao.get('setor')
            }),
            prioridade=prioridade
        )

    def _gerar_mensagem_variacao(
        self,
        investimento,
        variacao: float,
        preco_atual: float,
        preco_anterior: float,
        cotacao: Dict[str, Any]
    ) -> str:
        """Gera mensagem descritiva da variacao"""
        direcao = "subiu" if variacao > 0 else "caiu"
        valor_investido = investimento.valor_investido
        quantidade = investimento.quantidade_cotas
        valor_atual = quantidade * preco_atual
        lucro_prejuizo = valor_atual - valor_investido

        mensagem = f"""O ativo {investimento.ticker} ({investimento.nome}) {direcao} {abs(variacao):.2f}% hoje.

Detalhes da movimentacao:
- Preco anterior: R$ {preco_anterior:.2f}
- Preco atual: R$ {preco_atual:.2f}
- Sua posicao: {quantidade:.2f} cotas
- Valor atual da posicao: R$ {valor_atual:.2f}
- Resultado total: R$ {lucro_prejuizo:+.2f} ({((lucro_prejuizo/valor_investido)*100):.2f}%)

Volume negociado hoje: {cotacao.get('volume', 'N/A'):,}
Maxima do dia: R$ {cotacao.get('maxima', 0):.2f}
Minima do dia: R$ {cotacao.get('minima', 0):.2f}"""

        return mensagem

    def gerar_alerta(
        self,
        investimento,
        variacao: float,
        cotacao: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Gera alerta inteligente com recomendacao usando Claude.

        Args:
            investimento: Objeto Investimento
            variacao: Variacao percentual
            cotacao: Dados de cotacao (opcional)

        Returns:
            String com recomendacao da IA
        """
        if not self.client:
            return self._recomendacao_mock(investimento, variacao)

        # Preparar contexto
        valor_atual = investimento.quantidade_cotas * investimento.preco_atual
        lucro = valor_atual - investimento.valor_investido
        roi = (lucro / investimento.valor_investido * 100) if investimento.valor_investido > 0 else 0

        prompt = f"""Voce e um analista financeiro experiente. Analise a seguinte situacao e faca uma recomendacao clara e objetiva.

ATIVO: {investimento.ticker} ({investimento.nome})
TIPO: {investimento.tipo}
VARIACAO HOJE: {variacao:+.2f}%

POSICAO DO INVESTIDOR:
- Quantidade: {investimento.quantidade_cotas:.2f} cotas
- Preco medio de compra: R$ {investimento.preco_medio:.2f}
- Preco atual: R$ {investimento.preco_atual:.2f}
- Valor investido: R$ {investimento.valor_investido:.2f}
- Valor atual: R$ {valor_atual:.2f}
- Resultado: R$ {lucro:+.2f} ({roi:+.2f}%)

DADOS DO MERCADO HOJE:
{json.dumps(cotacao, indent=2, ensure_ascii=False) if cotacao else 'N/A'}

Considerando essa variacao {"positiva" if variacao > 0 else "negativa"} significativa, responda:
1. Qual sua avaliacao sobre esse movimento?
2. Qual a recomendacao: MANTER, COMPRAR MAIS ou VENDER (parcial ou total)?
3. Quais os principais riscos e oportunidades?

Seja direto e objetivo, maximo 4-5 frases."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            print(f"Erro ao gerar recomendacao IA: {e}")
            return self._recomendacao_mock(investimento, variacao)

    def _recomendacao_mock(self, investimento, variacao: float) -> str:
        """Recomendacao padrao quando IA nao esta disponivel"""
        if variacao > 0:
            return f"""Variacao positiva detectada em {investimento.ticker}.
Recomendacao: Avaliar realizacao parcial de lucros se a valorizacao atingir sua meta.
Mantenha a disciplina do seu plano de investimentos.
Configure a API Claude para analises personalizadas em tempo real."""
        else:
            return f"""Queda significativa em {investimento.ticker}.
Recomendacao: Avalie se os fundamentos do ativo mudaram antes de tomar decisao.
Quedas podem representar oportunidades de compra para longo prazo.
Configure a API Claude para analises personalizadas em tempo real."""

    def analisar_tendencia(self, ticker: str, periodo: str = "1mo") -> Dict[str, Any]:
        """
        Analisa tendencia de preco de um ativo.

        Args:
            ticker: Codigo do ativo
            periodo: Periodo de analise (1d, 5d, 1mo, 3mo, 6mo, 1y)

        Returns:
            Dict com analise de tendencia
        """
        # Buscar historico
        historico = self.analyzer.buscar_historico(ticker, periodo)

        if not historico or len(historico) < 2:
            return {
                "ticker": ticker,
                "periodo": periodo,
                "status": "dados_insuficientes",
                "message": "Dados historicos insuficientes para analise"
            }

        # Calcular metricas de tendencia
        precos = [h.get('fechamento', 0) for h in historico if h.get('fechamento')]

        if not precos:
            return {
                "ticker": ticker,
                "periodo": periodo,
                "status": "sem_precos"
            }

        preco_inicial = precos[0]
        preco_final = precos[-1]
        preco_maximo = max(precos)
        preco_minimo = min(precos)
        preco_medio = sum(precos) / len(precos)

        variacao_total = ((preco_final - preco_inicial) / preco_inicial) * 100 if preco_inicial > 0 else 0
        amplitude = ((preco_maximo - preco_minimo) / preco_minimo) * 100 if preco_minimo > 0 else 0

        # Determinar tendencia
        if variacao_total > 5:
            tendencia = "alta"
            descricao = "O ativo apresenta tendencia de alta no periodo analisado"
        elif variacao_total < -5:
            tendencia = "baixa"
            descricao = "O ativo apresenta tendencia de baixa no periodo analisado"
        else:
            tendencia = "lateral"
            descricao = "O ativo apresenta movimento lateral sem tendencia definida"

        # Calcular volatilidade simples (desvio padrao)
        media = preco_medio
        variancia = sum((p - media) ** 2 for p in precos) / len(precos)
        volatilidade = (variancia ** 0.5) / media * 100 if media > 0 else 0

        # Gerar analise com IA se disponivel
        analise_ia = None
        if self.client:
            analise_ia = self._analisar_tendencia_ia(ticker, tendencia, variacao_total, volatilidade, historico)

        return {
            "ticker": ticker,
            "periodo": periodo,
            "tendencia": tendencia,
            "descricao": descricao,
            "metricas": {
                "preco_inicial": round(preco_inicial, 2),
                "preco_final": round(preco_final, 2),
                "preco_maximo": round(preco_maximo, 2),
                "preco_minimo": round(preco_minimo, 2),
                "preco_medio": round(preco_medio, 2),
                "variacao_percentual": round(variacao_total, 2),
                "amplitude": round(amplitude, 2),
                "volatilidade": round(volatilidade, 2),
                "dias_analisados": len(precos)
            },
            "analise_ia": analise_ia,
            "data_analise": datetime.utcnow().isoformat()
        }

    def _analisar_tendencia_ia(
        self,
        ticker: str,
        tendencia: str,
        variacao: float,
        volatilidade: float,
        historico: List[Dict]
    ) -> str:
        """Gera analise de tendencia com IA"""
        prompt = f"""Analise a tendencia do ativo {ticker}:

Tendencia identificada: {tendencia.upper()}
Variacao no periodo: {variacao:+.2f}%
Volatilidade: {volatilidade:.2f}%
Dias analisados: {len(historico)}

Ultimos 5 precos de fechamento:
{json.dumps(historico[-5:], indent=2, ensure_ascii=False) if len(historico) >= 5 else json.dumps(historico, indent=2, ensure_ascii=False)}

Faca uma analise tecnica breve (3-4 frases) sobre:
1. Forca da tendencia atual
2. Niveis de suporte e resistencia aproximados
3. Perspectivas de curto prazo"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            print(f"Erro na analise de tendencia: {e}")
            return None

    def comparar_benchmark(self, user_id: int) -> Dict[str, Any]:
        """
        Compara performance da carteira do usuario vs benchmarks (IBOV, CDI).

        Args:
            user_id: ID do usuario

        Returns:
            Dict com comparativo de performance
        """
        from models import Investimento

        # Buscar investimentos do usuario
        investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

        if not investimentos:
            return {
                "status": "sem_investimentos",
                "message": "Nenhum investimento encontrado"
            }

        # Calcular performance da carteira
        total_investido = sum(i.valor_investido for i in investimentos)
        total_atual = sum(i.quantidade_cotas * i.preco_atual for i in investimentos)
        roi_carteira = ((total_atual - total_investido) / total_investido) * 100 if total_investido > 0 else 0

        # Calcular performance por tipo
        performance_por_tipo = {}
        for inv in investimentos:
            tipo = inv.tipo
            if tipo not in performance_por_tipo:
                performance_por_tipo[tipo] = {"investido": 0, "atual": 0}
            performance_por_tipo[tipo]["investido"] += inv.valor_investido
            performance_por_tipo[tipo]["atual"] += inv.quantidade_cotas * inv.preco_atual

        for tipo, valores in performance_por_tipo.items():
            roi = ((valores["atual"] - valores["investido"]) / valores["investido"]) * 100 if valores["investido"] > 0 else 0
            performance_por_tipo[tipo]["roi"] = round(roi, 2)

        # Buscar benchmark IBOV
        ibov_data = self._buscar_benchmark_ibov()

        # Calcular CDI acumulado (simplificado - proporcional ao ano)
        dias_no_ano = (datetime.now() - datetime(datetime.now().year, 1, 1)).days
        cdi_acumulado = (self.CDI_ANUAL / 365) * dias_no_ano

        # Gerar analise comparativa
        comparativo = {
            "carteira": {
                "total_investido": round(total_investido, 2),
                "total_atual": round(total_atual, 2),
                "lucro_prejuizo": round(total_atual - total_investido, 2),
                "roi_percentual": round(roi_carteira, 2)
            },
            "benchmarks": {
                "IBOV": {
                    "variacao_ytd": ibov_data.get("variacao", 0),
                    "diferenca_carteira": round(roi_carteira - ibov_data.get("variacao", 0), 2)
                },
                "CDI": {
                    "acumulado_ytd": round(cdi_acumulado, 2),
                    "diferenca_carteira": round(roi_carteira - cdi_acumulado, 2)
                }
            },
            "performance_por_tipo": performance_por_tipo,
            "analise": self._gerar_analise_benchmark(roi_carteira, ibov_data.get("variacao", 0), cdi_acumulado),
            "data_analise": datetime.utcnow().isoformat()
        }

        # Determinar se performance foi acima ou abaixo
        if roi_carteira > ibov_data.get("variacao", 0) and roi_carteira > cdi_acumulado:
            comparativo["status"] = "acima_benchmarks"
            comparativo["resumo"] = "Sua carteira esta superando os principais benchmarks!"
        elif roi_carteira > cdi_acumulado:
            comparativo["status"] = "acima_cdi"
            comparativo["resumo"] = "Sua carteira esta batendo o CDI, mas ficou abaixo do IBOV"
        else:
            comparativo["status"] = "abaixo_benchmarks"
            comparativo["resumo"] = "Sua carteira esta abaixo dos benchmarks - considere rebalanceamento"

        return comparativo

    def _buscar_benchmark_ibov(self) -> Dict[str, Any]:
        """Busca performance do IBOV"""
        try:
            cotacao = self.analyzer.buscar_cotacao("^BVSP")
            return {
                "preco": cotacao.get("preco", 0),
                "variacao": cotacao.get("variacao", 0)
            }
        except Exception:
            # Retornar mock se nao conseguir buscar
            return {"preco": 130000, "variacao": 8.5}

    def _gerar_analise_benchmark(self, roi_carteira: float, ibov: float, cdi: float) -> str:
        """Gera analise comparativa com IA"""
        if not self.client:
            if roi_carteira > ibov and roi_carteira > cdi:
                return "Sua carteira esta tendo uma excelente performance, superando IBOV e CDI."
            elif roi_carteira > cdi:
                return "Sua carteira esta superando a renda fixa (CDI), mas ficou abaixo da bolsa."
            else:
                return "Sua carteira esta performando abaixo dos benchmarks. Considere revisar sua estrategia."

        prompt = f"""Como consultor financeiro, analise este comparativo de carteira:

Rentabilidade da Carteira: {roi_carteira:+.2f}%
IBOV (YTD): {ibov:+.2f}%
CDI Acumulado (YTD): {cdi:+.2f}%

Diferenca vs IBOV: {roi_carteira - ibov:+.2f} pontos percentuais
Diferenca vs CDI: {roi_carteira - cdi:+.2f} pontos percentuais

Faca uma analise breve (3-4 frases) sobre:
1. Como a carteira esta performando em relacao aos benchmarks
2. Se o risco assumido esta sendo bem remunerado
3. Uma sugestao pratica de melhoria"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            print(f"Erro na analise de benchmark: {e}")
            return "Analise de benchmark nao disponivel. Configure a API Claude."

    def obter_resumo_mercado(self) -> Dict[str, Any]:
        """
        Obtem um resumo geral do mercado brasileiro.

        Returns:
            Dict com resumo de mercado
        """
        # Principais ativos para monitorar
        ativos_referencia = ["^BVSP", "PETR4", "VALE3", "ITUB4", "BBDC4", "WEGE3"]

        resumo_ativos = []
        for ticker in ativos_referencia:
            try:
                cotacao = self.analyzer.buscar_cotacao(ticker)
                resumo_ativos.append({
                    "ticker": ticker,
                    "preco": cotacao.get("preco", 0),
                    "variacao": cotacao.get("variacao", 0),
                    "nome": cotacao.get("nome", ticker)
                })
            except Exception:
                continue

        # Classificar por variacao
        altas = [a for a in resumo_ativos if a["variacao"] > 0]
        baixas = [a for a in resumo_ativos if a["variacao"] < 0]

        # Determinar sentimento geral
        variacao_media = sum(a["variacao"] for a in resumo_ativos) / len(resumo_ativos) if resumo_ativos else 0

        if variacao_media > 1:
            sentimento = "otimista"
        elif variacao_media < -1:
            sentimento = "pessimista"
        else:
            sentimento = "neutro"

        return {
            "data": datetime.utcnow().isoformat(),
            "sentimento_mercado": sentimento,
            "variacao_media": round(variacao_media, 2),
            "ativos_em_alta": len(altas),
            "ativos_em_baixa": len(baixas),
            "destaques": {
                "maior_alta": max(resumo_ativos, key=lambda x: x["variacao"]) if resumo_ativos else None,
                "maior_queda": min(resumo_ativos, key=lambda x: x["variacao"]) if resumo_ativos else None
            },
            "ativos_monitorados": resumo_ativos
        }

    def iniciar_monitoramento_background(self, user_id: int, intervalo_minutos: int = 30):
        """
        Inicia monitoramento em background para um usuario.

        Args:
            user_id: ID do usuario
            intervalo_minutos: Intervalo entre verificacoes
        """
        if user_id in self._monitoring_threads and self._monitoring_threads[user_id].is_alive():
            return {"status": "ja_ativo", "message": "Monitoramento ja esta ativo"}

        stop_flag = threading.Event()
        self._stop_flags[user_id] = stop_flag

        def monitor_loop():
            while not stop_flag.is_set():
                try:
                    self.monitorar_carteira(user_id)
                except Exception as e:
                    print(f"Erro no monitoramento do usuario {user_id}: {e}")

                # Aguardar intervalo ou ate flag de parada
                stop_flag.wait(intervalo_minutos * 60)

        thread = threading.Thread(target=monitor_loop, daemon=True)
        thread.start()
        self._monitoring_threads[user_id] = thread

        return {
            "status": "iniciado",
            "user_id": user_id,
            "intervalo_minutos": intervalo_minutos
        }

    def parar_monitoramento_background(self, user_id: int):
        """Para monitoramento em background de um usuario"""
        if user_id in self._stop_flags:
            self._stop_flags[user_id].set()
            del self._stop_flags[user_id]

        if user_id in self._monitoring_threads:
            del self._monitoring_threads[user_id]

        return {"status": "parado", "user_id": user_id}

    def is_monitoring_active(self, user_id: int) -> bool:
        """Verifica se monitoramento esta ativo para um usuario"""
        return (
            user_id in self._monitoring_threads and
            self._monitoring_threads[user_id].is_alive()
        )
