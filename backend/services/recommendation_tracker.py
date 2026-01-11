"""
RecommendationTracker - Sistema de feedback loop para recomendacoes de IA

Este servico gerencia o ciclo de vida das recomendacoes de IA:
1. Registra todas as recomendacoes feitas
2. Coleta feedback dos usuarios
3. Calcula metricas de acuracia
4. Ajusta prompts baseado em performance historica
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from sqlalchemy import func, extract
import statistics
import json

from database import db
from models import (
    AIRecommendation,
    RecommendationFeedback,
    RecommendationAccuracy,
    TipoRecomendacao
)


class RecommendationTracker:
    """
    Gerenciador de tracking e feedback de recomendacoes de IA
    """

    # Thresholds para ajuste de prompts
    ACCURACY_THRESHOLD_LOW = 0.5  # Abaixo de 50% - precisa melhorar
    ACCURACY_THRESHOLD_HIGH = 0.8  # Acima de 80% - esta bom
    MIN_SAMPLES_FOR_ANALYSIS = 10  # Minimo de amostras para calcular acuracia

    def __init__(self):
        self.tipos_validos = ['investimento', 'despesa', 'meta', 'geral']

    def registrar_recomendacao(
        self,
        user_id: int,
        tipo: str,
        conteudo: Dict[str, Any],
        modelo: str,
        prompt: Optional[str] = None,
        contexto: Optional[Dict[str, Any]] = None,
        confianca: Optional[float] = None
    ) -> AIRecommendation:
        """
        Registra uma nova recomendacao de IA no sistema

        Args:
            user_id: ID do usuario que recebeu a recomendacao
            tipo: Tipo da recomendacao (investimento, despesa, meta, geral)
            conteudo: Conteudo estruturado da recomendacao (JSON)
            modelo: Nome do modelo usado (ex: claude-sonnet-4-20250514)
            prompt: Prompt que gerou a recomendacao (opcional)
            contexto: Dados de contexto usados na geracao (opcional)
            confianca: Score de confianca 0-1 (opcional)

        Returns:
            AIRecommendation: Objeto da recomendacao criada
        """
        if tipo not in self.tipos_validos:
            raise ValueError(f"Tipo invalido: {tipo}. Validos: {self.tipos_validos}")

        recommendation = AIRecommendation(
            user_id=user_id,
            tipo=tipo,
            conteudo=conteudo,
            modelo_usado=modelo,
            prompt_usado=prompt,
            contexto=contexto,
            confianca=confianca
        )

        db.session.add(recommendation)
        db.session.commit()

        return recommendation

    def registrar_feedback(
        self,
        recommendation_id: int,
        user_id: int,
        seguiu: bool,
        resultado_real: Optional[float] = None,
        resultado_previsto: Optional[float] = None,
        utilidade: Optional[int] = None,
        comentario: Optional[str] = None
    ) -> RecommendationFeedback:
        """
        Registra feedback do usuario sobre uma recomendacao

        Args:
            recommendation_id: ID da recomendacao
            user_id: ID do usuario dando feedback
            seguiu: Se o usuario seguiu a recomendacao
            resultado_real: Resultado obtido (ex: ROI real)
            resultado_previsto: Resultado que foi previsto pela IA
            utilidade: Rating de 1-5 sobre utilidade
            comentario: Comentario do usuario

        Returns:
            RecommendationFeedback: Objeto do feedback criado
        """
        # Verificar se recomendacao existe
        recommendation = AIRecommendation.query.get(recommendation_id)
        if not recommendation:
            raise ValueError(f"Recomendacao {recommendation_id} nao encontrada")

        # Verificar se ja existe feedback deste usuario para esta recomendacao
        existing = RecommendationFeedback.query.filter_by(
            recommendation_id=recommendation_id,
            user_id=user_id
        ).first()

        if existing:
            # Atualizar feedback existente
            existing.seguiu_recomendacao = seguiu
            existing.resultado_real = resultado_real
            existing.resultado_previsto = resultado_previsto
            existing.utilidade = utilidade
            existing.comentario = comentario
            db.session.commit()
            feedback = existing
        else:
            # Criar novo feedback
            feedback = RecommendationFeedback(
                recommendation_id=recommendation_id,
                user_id=user_id,
                seguiu_recomendacao=seguiu,
                resultado_real=resultado_real,
                resultado_previsto=resultado_previsto,
                utilidade=utilidade,
                comentario=comentario
            )
            db.session.add(feedback)
            db.session.commit()

        # Atualizar metricas de acuracia
        self._atualizar_metricas_acuracia(recommendation.tipo)

        return feedback

    def calcular_acuracia(
        self,
        tipo: Optional[str] = None,
        periodo: Optional[str] = None,
        modelo: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calcula metricas de acuracia das recomendacoes

        Args:
            tipo: Filtrar por tipo de recomendacao
            periodo: Periodo no formato "YYYY-MM" ou "YYYY"
            modelo: Filtrar por modelo especifico

        Returns:
            Dict com metricas de acuracia
        """
        # Query base
        query = db.session.query(
            AIRecommendation,
            RecommendationFeedback
        ).join(
            RecommendationFeedback,
            AIRecommendation.id == RecommendationFeedback.recommendation_id
        )

        # Aplicar filtros
        if tipo:
            query = query.filter(AIRecommendation.tipo == tipo)
        if modelo:
            query = query.filter(AIRecommendation.modelo_usado == modelo)
        if periodo:
            if len(periodo) == 7:  # YYYY-MM
                ano, mes = periodo.split('-')
                query = query.filter(
                    extract('year', AIRecommendation.created_at) == int(ano),
                    extract('month', AIRecommendation.created_at) == int(mes)
                )
            elif len(periodo) == 4:  # YYYY
                query = query.filter(
                    extract('year', AIRecommendation.created_at) == int(periodo)
                )

        results = query.all()

        if not results:
            return {
                "total_recomendacoes": 0,
                "com_feedback": 0,
                "acertos": 0,
                "taxa_acerto": 0.0,
                "taxa_adesao": 0.0,
                "erro_medio": None,
                "desvio_padrao": None,
                "utilidade_media": None,
                "suficiente_para_analise": False
            }

        # Calcular metricas
        total = len(results)
        seguiram = sum(1 for r, f in results if f.seguiu_recomendacao)

        # Calcular acertos (resultado_real >= resultado_previsto ou feedback positivo)
        acertos = 0
        erros = []
        utilidades = []

        for rec, feedback in results:
            if feedback.resultado_real is not None and feedback.resultado_previsto is not None:
                erro = abs(feedback.resultado_real - feedback.resultado_previsto)
                erros.append(erro)
                # Considera acerto se resultado real >= 80% do previsto
                if feedback.resultado_real >= (feedback.resultado_previsto * 0.8):
                    acertos += 1
            elif feedback.utilidade is not None and feedback.utilidade >= 4:
                acertos += 1

            if feedback.utilidade is not None:
                utilidades.append(feedback.utilidade)

        taxa_acerto = acertos / total if total > 0 else 0
        taxa_adesao = seguiram / total if total > 0 else 0
        erro_medio = statistics.mean(erros) if erros else None
        desvio_padrao = statistics.stdev(erros) if len(erros) > 1 else None
        utilidade_media = statistics.mean(utilidades) if utilidades else None

        return {
            "total_recomendacoes": total,
            "com_feedback": total,
            "acertos": acertos,
            "taxa_acerto": round(taxa_acerto * 100, 2),
            "taxa_adesao": round(taxa_adesao * 100, 2),
            "erro_medio": round(erro_medio, 4) if erro_medio else None,
            "desvio_padrao": round(desvio_padrao, 4) if desvio_padrao else None,
            "utilidade_media": round(utilidade_media, 2) if utilidade_media else None,
            "suficiente_para_analise": total >= self.MIN_SAMPLES_FOR_ANALYSIS
        }

    def gerar_relatorio_performance(self) -> Dict[str, Any]:
        """
        Gera relatorio completo de performance das recomendacoes

        Returns:
            Dict com relatorio detalhado por tipo, modelo e periodo
        """
        relatorio = {
            "gerado_em": datetime.utcnow().isoformat(),
            "resumo_geral": {},
            "por_tipo": {},
            "por_modelo": {},
            "tendencias": {},
            "insights": []
        }

        # Resumo geral
        relatorio["resumo_geral"] = self.calcular_acuracia()

        # Por tipo
        for tipo in self.tipos_validos:
            relatorio["por_tipo"][tipo] = self.calcular_acuracia(tipo=tipo)

        # Por modelo (ultimos modelos usados)
        modelos = db.session.query(
            AIRecommendation.modelo_usado
        ).distinct().all()

        for (modelo,) in modelos:
            relatorio["por_modelo"][modelo] = self.calcular_acuracia(modelo=modelo)

        # Tendencias mensais (ultimos 6 meses)
        hoje = datetime.utcnow()
        tendencias = []
        for i in range(6):
            data = hoje - timedelta(days=30 * i)
            periodo = data.strftime("%Y-%m")
            metricas = self.calcular_acuracia(periodo=periodo)
            if metricas["total_recomendacoes"] > 0:
                tendencias.append({
                    "periodo": periodo,
                    "metricas": metricas
                })

        relatorio["tendencias"] = tendencias

        # Gerar insights
        relatorio["insights"] = self._gerar_insights(relatorio)

        return relatorio

    def _gerar_insights(self, relatorio: Dict[str, Any]) -> List[str]:
        """Gera insights baseados no relatorio de performance"""
        insights = []

        resumo = relatorio["resumo_geral"]

        # Insight sobre volume
        if resumo["total_recomendacoes"] < self.MIN_SAMPLES_FOR_ANALYSIS:
            insights.append(
                f"Dados insuficientes: apenas {resumo['total_recomendacoes']} "
                f"recomendacoes com feedback. Minimo recomendado: {self.MIN_SAMPLES_FOR_ANALYSIS}"
            )
            return insights

        # Insight sobre taxa de acerto
        taxa_acerto = resumo.get("taxa_acerto", 0)
        if taxa_acerto < self.ACCURACY_THRESHOLD_LOW * 100:
            insights.append(
                f"Taxa de acerto baixa ({taxa_acerto}%). "
                "Recomenda-se revisar os prompts e dados de contexto."
            )
        elif taxa_acerto >= self.ACCURACY_THRESHOLD_HIGH * 100:
            insights.append(
                f"Excelente taxa de acerto ({taxa_acerto}%). "
                "O sistema esta performando bem."
            )

        # Insight sobre adesao
        taxa_adesao = resumo.get("taxa_adesao", 0)
        if taxa_adesao < 30:
            insights.append(
                f"Taxa de adesao baixa ({taxa_adesao}%). "
                "Usuarios nao estao seguindo as recomendacoes. "
                "Considere melhorar a comunicacao ou relevancia."
            )

        # Insights por tipo
        for tipo, metricas in relatorio["por_tipo"].items():
            if metricas["total_recomendacoes"] >= 5:
                tipo_acerto = metricas.get("taxa_acerto", 0)
                if tipo_acerto < self.ACCURACY_THRESHOLD_LOW * 100:
                    insights.append(
                        f"Recomendacoes de '{tipo}' tem performance baixa ({tipo_acerto}%). "
                        f"Foco de melhoria."
                    )

        # Insight sobre tendencia
        tendencias = relatorio.get("tendencias", [])
        if len(tendencias) >= 3:
            taxas_recentes = [
                t["metricas"].get("taxa_acerto", 0)
                for t in tendencias[:3]
                if t["metricas"]["total_recomendacoes"] > 0
            ]
            if len(taxas_recentes) >= 2:
                if taxas_recentes[0] < taxas_recentes[-1]:
                    insights.append(
                        "Tendencia de queda na acuracia. Investigar causas."
                    )
                elif taxas_recentes[0] > taxas_recentes[-1]:
                    insights.append(
                        "Tendencia positiva na acuracia. Bom progresso!"
                    )

        return insights

    def ajustar_prompts_baseado_em_feedback(self) -> Dict[str, Any]:
        """
        Analisa feedback e sugere ajustes nos prompts

        Returns:
            Dict com sugestoes de ajuste por tipo de recomendacao
        """
        ajustes = {
            "gerado_em": datetime.utcnow().isoformat(),
            "ajustes_por_tipo": {},
            "contexto_adicional": {}
        }

        for tipo in self.tipos_validos:
            acuracia = self.calcular_acuracia(tipo=tipo)
            ajuste = {
                "acuracia_atual": acuracia,
                "ajustes_sugeridos": [],
                "exemplos_sucesso": [],
                "exemplos_falha": []
            }

            if acuracia["total_recomendacoes"] < self.MIN_SAMPLES_FOR_ANALYSIS:
                ajuste["ajustes_sugeridos"].append(
                    "Coletar mais feedback antes de ajustar prompts"
                )
                ajustes["ajustes_por_tipo"][tipo] = ajuste
                continue

            # Buscar exemplos de sucesso e falha
            exemplos = self._buscar_exemplos_feedback(tipo)
            ajuste["exemplos_sucesso"] = exemplos["sucesso"]
            ajuste["exemplos_falha"] = exemplos["falha"]

            # Sugestoes baseadas na performance
            taxa_acerto = acuracia.get("taxa_acerto", 0)

            if taxa_acerto < self.ACCURACY_THRESHOLD_LOW * 100:
                ajuste["ajustes_sugeridos"].extend([
                    "Incluir mais contexto historico nas recomendacoes",
                    "Ser mais conservador nas previsoes",
                    "Adicionar disclaimers sobre incertezas",
                    f"Analisar padroes dos {len(exemplos['falha'])} casos de falha"
                ])
            elif taxa_acerto < self.ACCURACY_THRESHOLD_HIGH * 100:
                ajuste["ajustes_sugeridos"].extend([
                    "Refinar criterios de recomendacao",
                    "Considerar mais variaveis de mercado",
                    "Melhorar calibracao de confianca"
                ])
            else:
                ajuste["ajustes_sugeridos"].append(
                    "Performance satisfatoria. Manter abordagem atual."
                )

            # Analisar comentarios de usuarios
            comentarios_negativos = self._analisar_comentarios(tipo, positivos=False)
            if comentarios_negativos:
                ajuste["feedback_usuarios"] = comentarios_negativos
                ajuste["ajustes_sugeridos"].append(
                    "Revisar feedback negativo dos usuarios para identificar padroes"
                )

            ajustes["ajustes_por_tipo"][tipo] = ajuste

        # Contexto adicional para prompts
        ajustes["contexto_adicional"] = self._gerar_contexto_para_prompts()

        return ajustes

    def _buscar_exemplos_feedback(
        self,
        tipo: str,
        limite: int = 5
    ) -> Dict[str, List[Dict]]:
        """Busca exemplos de recomendacoes com sucesso e falha"""
        exemplos = {"sucesso": [], "falha": []}

        # Buscar recomendacoes com feedback
        query = db.session.query(
            AIRecommendation,
            RecommendationFeedback
        ).join(
            RecommendationFeedback,
            AIRecommendation.id == RecommendationFeedback.recommendation_id
        ).filter(
            AIRecommendation.tipo == tipo
        )

        for rec, feedback in query.all():
            exemplo = {
                "conteudo": rec.conteudo,
                "resultado_previsto": feedback.resultado_previsto,
                "resultado_real": feedback.resultado_real,
                "utilidade": feedback.utilidade,
                "comentario": feedback.comentario
            }

            # Classificar como sucesso ou falha
            is_sucesso = False
            if feedback.resultado_real is not None and feedback.resultado_previsto is not None:
                if feedback.resultado_real >= (feedback.resultado_previsto * 0.8):
                    is_sucesso = True
            elif feedback.utilidade is not None and feedback.utilidade >= 4:
                is_sucesso = True

            if is_sucesso and len(exemplos["sucesso"]) < limite:
                exemplos["sucesso"].append(exemplo)
            elif not is_sucesso and len(exemplos["falha"]) < limite:
                exemplos["falha"].append(exemplo)

        return exemplos

    def _analisar_comentarios(
        self,
        tipo: str,
        positivos: bool = False
    ) -> List[str]:
        """Extrai comentarios de feedback para analise"""
        query = db.session.query(
            RecommendationFeedback.comentario,
            RecommendationFeedback.utilidade
        ).join(
            AIRecommendation,
            AIRecommendation.id == RecommendationFeedback.recommendation_id
        ).filter(
            AIRecommendation.tipo == tipo,
            RecommendationFeedback.comentario.isnot(None)
        )

        comentarios = []
        for comentario, utilidade in query.all():
            if comentario:
                if positivos and utilidade and utilidade >= 4:
                    comentarios.append(comentario)
                elif not positivos and utilidade and utilidade <= 2:
                    comentarios.append(comentario)

        return comentarios[:10]  # Limitar a 10 comentarios

    def _gerar_contexto_para_prompts(self) -> Dict[str, Any]:
        """
        Gera contexto adicional que deve ser incluido nos prompts
        baseado no historico de performance
        """
        contexto = {
            "acuracia_historica": {},
            "ajustes_recomendados": [],
            "disclaimer_necessario": False
        }

        for tipo in self.tipos_validos:
            acuracia = self.calcular_acuracia(tipo=tipo)
            if acuracia["total_recomendacoes"] >= self.MIN_SAMPLES_FOR_ANALYSIS:
                contexto["acuracia_historica"][tipo] = {
                    "taxa_acerto": acuracia.get("taxa_acerto"),
                    "erro_medio": acuracia.get("erro_medio")
                }

                if acuracia.get("taxa_acerto", 0) < self.ACCURACY_THRESHOLD_LOW * 100:
                    contexto["disclaimer_necessario"] = True

        if contexto["disclaimer_necessario"]:
            contexto["ajustes_recomendados"].append(
                "Incluir disclaimer sobre incerteza nas recomendacoes"
            )

        return contexto

    def _atualizar_metricas_acuracia(self, tipo: str) -> None:
        """Atualiza a tabela de metricas de acuracia"""
        periodo_atual = datetime.utcnow().strftime("%Y-%m")

        metricas = self.calcular_acuracia(tipo=tipo, periodo=periodo_atual)

        # Buscar ou criar registro
        accuracy = RecommendationAccuracy.query.filter_by(
            tipo=tipo,
            periodo=periodo_atual
        ).first()

        if not accuracy:
            accuracy = RecommendationAccuracy(
                tipo=tipo,
                periodo=periodo_atual
            )
            db.session.add(accuracy)

        accuracy.total_recomendacoes = metricas["total_recomendacoes"]
        accuracy.acertos = metricas["acertos"]
        accuracy.taxa_acerto = metricas["taxa_acerto"]
        accuracy.erro_medio = metricas.get("erro_medio")
        accuracy.desvio_padrao = metricas.get("desvio_padrao")

        db.session.commit()

    def obter_recomendacoes_pendentes_feedback(
        self,
        user_id: int,
        dias_atras: int = 30
    ) -> List[AIRecommendation]:
        """
        Retorna recomendacoes que ainda nao tem feedback do usuario

        Args:
            user_id: ID do usuario
            dias_atras: Quantos dias atras buscar

        Returns:
            Lista de recomendacoes pendentes de feedback
        """
        data_limite = datetime.utcnow() - timedelta(days=dias_atras)

        # Subquery para encontrar recomendacoes com feedback
        subquery = db.session.query(
            RecommendationFeedback.recommendation_id
        ).filter(
            RecommendationFeedback.user_id == user_id
        ).subquery()

        # Buscar recomendacoes sem feedback
        recomendacoes = AIRecommendation.query.filter(
            AIRecommendation.user_id == user_id,
            AIRecommendation.created_at >= data_limite,
            ~AIRecommendation.id.in_(subquery)
        ).order_by(
            AIRecommendation.created_at.desc()
        ).all()

        return recomendacoes

    def obter_estatisticas_usuario(self, user_id: int) -> Dict[str, Any]:
        """
        Retorna estatisticas de recomendacoes para um usuario

        Args:
            user_id: ID do usuario

        Returns:
            Dict com estatisticas do usuario
        """
        # Total de recomendacoes recebidas
        total_recomendacoes = AIRecommendation.query.filter_by(
            user_id=user_id
        ).count()

        # Total de feedbacks dados
        total_feedbacks = RecommendationFeedback.query.filter_by(
            user_id=user_id
        ).count()

        # Taxa de seguimento
        feedbacks_seguiram = RecommendationFeedback.query.filter_by(
            user_id=user_id,
            seguiu_recomendacao=True
        ).count()

        taxa_seguimento = (
            feedbacks_seguiram / total_feedbacks * 100
            if total_feedbacks > 0 else 0
        )

        # Utilidade media
        utilidade = db.session.query(
            func.avg(RecommendationFeedback.utilidade)
        ).filter(
            RecommendationFeedback.user_id == user_id,
            RecommendationFeedback.utilidade.isnot(None)
        ).scalar()

        # Recomendacoes pendentes
        pendentes = len(self.obter_recomendacoes_pendentes_feedback(user_id))

        return {
            "total_recomendacoes": total_recomendacoes,
            "total_feedbacks": total_feedbacks,
            "taxa_feedback": round(total_feedbacks / total_recomendacoes * 100, 2) if total_recomendacoes > 0 else 0,
            "taxa_seguimento": round(taxa_seguimento, 2),
            "utilidade_media": round(utilidade, 2) if utilidade else None,
            "pendentes_feedback": pendentes
        }


# Instancia global do tracker
recommendation_tracker = RecommendationTracker()
