"""
Spending Anomaly Detection Service

This service analyzes user spending patterns over the last 90 days
and detects anomalies using statistical methods combined with AI insights.

Types of anomalies detected:
- Unusual spending amount in a category (z-score based)
- New recurring expense patterns
- Sudden increase in overall spending
- Unusual merchant/description for a category
"""

import anthropic
import os
import json
import statistics
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum


class AnomalyType(Enum):
    """Types of spending anomalies"""
    VALOR_INCOMUM = "valor_incomum"
    NOVO_RECORRENTE = "novo_recorrente"
    AUMENTO_GERAL = "aumento_geral"
    DESCRICAO_INCOMUM = "descricao_incomum"


class Severity(Enum):
    """Anomaly severity levels"""
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"


@dataclass
class DetectedAnomaly:
    """Represents a detected spending anomaly"""
    tipo: str
    severidade: str
    descricao: str
    expense_id: Optional[int] = None
    categoria: Optional[str] = None
    valor_esperado: Optional[float] = None
    valor_real: Optional[float] = None
    desvio_percentual: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tipo": self.tipo,
            "severidade": self.severidade,
            "descricao": self.descricao,
            "expense_id": self.expense_id,
            "categoria": self.categoria,
            "valor_esperado": self.valor_esperado,
            "valor_real": self.valor_real,
            "desvio_percentual": self.desvio_percentual
        }


@dataclass
class CategoryStats:
    """Statistical profile for a spending category"""
    categoria: str
    total_gastos: float = 0.0
    quantidade: int = 0
    media: float = 0.0
    desvio_padrao: float = 0.0
    minimo: float = 0.0
    maximo: float = 0.0
    valores: List[float] = field(default_factory=list)
    descricoes: List[str] = field(default_factory=list)

    def calculate_stats(self):
        """Calculate statistics from values"""
        if not self.valores:
            return

        self.quantidade = len(self.valores)
        self.total_gastos = sum(self.valores)
        self.media = statistics.mean(self.valores)
        self.minimo = min(self.valores)
        self.maximo = max(self.valores)

        if len(self.valores) >= 2:
            self.desvio_padrao = statistics.stdev(self.valores)
        else:
            self.desvio_padrao = 0.0

    def z_score(self, value: float) -> float:
        """Calculate z-score for a value"""
        if self.desvio_padrao == 0:
            return 0.0
        return (value - self.media) / self.desvio_padrao


@dataclass
class WeeklySpending:
    """Weekly spending aggregation"""
    semana: int
    ano: int
    total: float = 0.0
    por_categoria: Dict[str, float] = field(default_factory=dict)


class SpendingAnomalyDetector:
    """
    AI-powered spending anomaly detector.

    Analyzes spending patterns using statistical methods and Claude AI
    to provide human-readable insights about detected anomalies.
    """

    # Thresholds for anomaly detection
    Z_SCORE_THRESHOLD = 2.0  # Standard deviations for unusual spending
    SPENDING_INCREASE_THRESHOLD = 0.5  # 50% increase threshold
    MIN_SAMPLES_FOR_STATS = 3  # Minimum transactions for reliable statistics
    RECURRING_THRESHOLD = 3  # Minimum occurrences for recurring pattern

    # Model for AI insights
    AI_MODEL = "claude-sonnet-4-20250514"
    MAX_TOKENS = 2048

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

    def analyze_user_spending(
        self,
        despesas: List[Dict[str, Any]],
        dias: int = 90
    ) -> List[DetectedAnomaly]:
        """
        Analyze user spending and detect anomalies.

        Args:
            despesas: List of expense dictionaries
            dias: Number of days to analyze (default 90)

        Returns:
            List of detected anomalies
        """
        if not despesas:
            return []

        # Filter expenses within the analysis period
        cutoff_date = datetime.utcnow() - timedelta(days=dias)
        despesas_periodo = self._filter_by_date(despesas, cutoff_date)

        if not despesas_periodo:
            return []

        # Build statistical profiles
        category_stats = self._build_category_stats(despesas_periodo)
        weekly_spending = self._build_weekly_spending(despesas_periodo)

        # Detect different types of anomalies
        anomalies = []

        # 1. Detect unusual spending amounts in categories
        anomalies.extend(
            self._detect_unusual_amounts(despesas_periodo, category_stats)
        )

        # 2. Detect new recurring patterns
        anomalies.extend(
            self._detect_new_recurring_patterns(despesas_periodo)
        )

        # 3. Detect sudden overall spending increase
        anomalies.extend(
            self._detect_spending_increase(weekly_spending)
        )

        # 4. Detect unusual merchants/descriptions
        anomalies.extend(
            self._detect_unusual_descriptions(despesas_periodo, category_stats)
        )

        # Generate AI insights for anomalies
        if anomalies and self.client:
            anomalies = self._enrich_with_ai_insights(anomalies, category_stats)

        return anomalies

    def _filter_by_date(
        self,
        despesas: List[Dict[str, Any]],
        cutoff_date: datetime
    ) -> List[Dict[str, Any]]:
        """Filter expenses by date"""
        filtered = []
        for d in despesas:
            data_str = d.get('data')
            if data_str:
                if isinstance(data_str, str):
                    try:
                        data = datetime.fromisoformat(data_str.replace('Z', '+00:00'))
                    except ValueError:
                        continue
                elif isinstance(data_str, datetime):
                    data = data_str
                else:
                    continue

                # Make comparison timezone-naive
                if data.tzinfo:
                    data = data.replace(tzinfo=None)

                if data >= cutoff_date:
                    filtered.append(d)
        return filtered

    def _build_category_stats(
        self,
        despesas: List[Dict[str, Any]]
    ) -> Dict[str, CategoryStats]:
        """Build statistical profile for each category"""
        stats = defaultdict(lambda: CategoryStats(categoria=""))

        for d in despesas:
            categoria = d.get('categoria', 'Outros')
            valor = d.get('valor', 0)
            descricao = d.get('descricao', '')

            if categoria not in stats:
                stats[categoria] = CategoryStats(categoria=categoria)

            stats[categoria].valores.append(valor)
            stats[categoria].descricoes.append(descricao.lower())

        # Calculate statistics for each category
        for stat in stats.values():
            stat.calculate_stats()

        return dict(stats)

    def _build_weekly_spending(
        self,
        despesas: List[Dict[str, Any]]
    ) -> List[WeeklySpending]:
        """Build weekly spending aggregations"""
        weekly = defaultdict(lambda: WeeklySpending(semana=0, ano=0))

        for d in despesas:
            data_str = d.get('data')
            if data_str:
                if isinstance(data_str, str):
                    try:
                        data = datetime.fromisoformat(data_str.replace('Z', '+00:00'))
                    except ValueError:
                        continue
                elif isinstance(data_str, datetime):
                    data = data_str
                else:
                    continue

                # Get ISO week
                ano, semana, _ = data.isocalendar()
                key = f"{ano}-{semana}"

                if key not in weekly:
                    weekly[key] = WeeklySpending(semana=semana, ano=ano)

                valor = d.get('valor', 0)
                categoria = d.get('categoria', 'Outros')

                weekly[key].total += valor
                if categoria not in weekly[key].por_categoria:
                    weekly[key].por_categoria[categoria] = 0
                weekly[key].por_categoria[categoria] += valor

        # Sort by year and week
        return sorted(
            weekly.values(),
            key=lambda w: (w.ano, w.semana)
        )

    def _detect_unusual_amounts(
        self,
        despesas: List[Dict[str, Any]],
        category_stats: Dict[str, CategoryStats]
    ) -> List[DetectedAnomaly]:
        """Detect expenses with unusual amounts using z-score"""
        anomalies = []

        for d in despesas:
            categoria = d.get('categoria', 'Outros')
            valor = d.get('valor', 0)
            expense_id = d.get('id')

            stats = category_stats.get(categoria)
            if not stats or stats.quantidade < self.MIN_SAMPLES_FOR_STATS:
                continue

            z_score = stats.z_score(valor)

            if abs(z_score) >= self.Z_SCORE_THRESHOLD:
                # Determine severity based on z-score
                if abs(z_score) >= 3.5:
                    severidade = Severity.ALTA.value
                elif abs(z_score) >= 2.5:
                    severidade = Severity.MEDIA.value
                else:
                    severidade = Severity.BAIXA.value

                desvio_pct = ((valor - stats.media) / stats.media * 100) if stats.media > 0 else 0

                anomalies.append(DetectedAnomaly(
                    tipo=AnomalyType.VALOR_INCOMUM.value,
                    severidade=severidade,
                    descricao=f"Gasto de R$ {valor:.2f} em {categoria} esta {abs(desvio_pct):.0f}% {'acima' if valor > stats.media else 'abaixo'} da media (R$ {stats.media:.2f})",
                    expense_id=expense_id,
                    categoria=categoria,
                    valor_esperado=stats.media,
                    valor_real=valor,
                    desvio_percentual=desvio_pct
                ))

        return anomalies

    def _detect_new_recurring_patterns(
        self,
        despesas: List[Dict[str, Any]]
    ) -> List[DetectedAnomaly]:
        """Detect new recurring expense patterns"""
        anomalies = []

        # Group by similar descriptions (case insensitive)
        desc_groups = defaultdict(list)
        for d in despesas:
            desc = d.get('descricao', '').lower().strip()
            if desc:
                # Normalize description for grouping
                normalized = self._normalize_description(desc)
                desc_groups[normalized].append(d)

        # Check for recurring patterns
        cutoff_recent = datetime.utcnow() - timedelta(days=30)
        cutoff_old = datetime.utcnow() - timedelta(days=60)

        for desc, expenses in desc_groups.items():
            if len(expenses) >= self.RECURRING_THRESHOLD:
                # Check if this is a new pattern (appeared recently)
                recent_count = 0
                old_count = 0

                for e in expenses:
                    data_str = e.get('data')
                    if data_str:
                        if isinstance(data_str, str):
                            try:
                                data = datetime.fromisoformat(data_str.replace('Z', '+00:00'))
                            except ValueError:
                                continue
                        elif isinstance(data_str, datetime):
                            data = data_str
                        else:
                            continue

                        if data.tzinfo:
                            data = data.replace(tzinfo=None)

                        if data >= cutoff_recent:
                            recent_count += 1
                        elif data >= cutoff_old:
                            old_count += 1

                # New recurring pattern: many recent, few old
                if recent_count >= 2 and old_count == 0:
                    valores = [e.get('valor', 0) for e in expenses]
                    valor_total = sum(valores)
                    categoria = expenses[0].get('categoria', 'Outros')

                    anomalies.append(DetectedAnomaly(
                        tipo=AnomalyType.NOVO_RECORRENTE.value,
                        severidade=Severity.MEDIA.value,
                        descricao=f"Novo gasto recorrente detectado: '{desc}' com {len(expenses)} ocorrencias totalizando R$ {valor_total:.2f}",
                        categoria=categoria,
                        valor_real=valor_total,
                        desvio_percentual=None
                    ))

        return anomalies

    def _detect_spending_increase(
        self,
        weekly_spending: List[WeeklySpending]
    ) -> List[DetectedAnomaly]:
        """Detect sudden increase in overall spending"""
        anomalies = []

        if len(weekly_spending) < 4:
            return anomalies

        # Compare last 2 weeks with previous 4 weeks average
        recent_weeks = weekly_spending[-2:]
        previous_weeks = weekly_spending[-6:-2] if len(weekly_spending) >= 6 else weekly_spending[:-2]

        if not previous_weeks:
            return anomalies

        recent_avg = sum(w.total for w in recent_weeks) / len(recent_weeks)
        previous_avg = sum(w.total for w in previous_weeks) / len(previous_weeks)

        if previous_avg > 0:
            increase_pct = (recent_avg - previous_avg) / previous_avg

            if increase_pct >= self.SPENDING_INCREASE_THRESHOLD:
                # Determine severity
                if increase_pct >= 1.0:  # 100%+ increase
                    severidade = Severity.ALTA.value
                elif increase_pct >= 0.75:  # 75%+ increase
                    severidade = Severity.MEDIA.value
                else:
                    severidade = Severity.BAIXA.value

                anomalies.append(DetectedAnomaly(
                    tipo=AnomalyType.AUMENTO_GERAL.value,
                    severidade=severidade,
                    descricao=f"Aumento de {increase_pct*100:.0f}% nos gastos das ultimas 2 semanas (R$ {recent_avg:.2f}/semana) comparado com as semanas anteriores (R$ {previous_avg:.2f}/semana)",
                    valor_esperado=previous_avg,
                    valor_real=recent_avg,
                    desvio_percentual=increase_pct * 100
                ))

        return anomalies

    def _detect_unusual_descriptions(
        self,
        despesas: List[Dict[str, Any]],
        category_stats: Dict[str, CategoryStats]
    ) -> List[DetectedAnomaly]:
        """Detect unusual merchants/descriptions for a category"""
        anomalies = []

        # Build vocabulary for each category
        category_vocab = {}
        for categoria, stats in category_stats.items():
            words = set()
            for desc in stats.descricoes:
                words.update(desc.split())
            category_vocab[categoria] = words

        # Check recent expenses for unusual descriptions
        cutoff = datetime.utcnow() - timedelta(days=14)

        for d in despesas:
            data_str = d.get('data')
            if data_str:
                if isinstance(data_str, str):
                    try:
                        data = datetime.fromisoformat(data_str.replace('Z', '+00:00'))
                    except ValueError:
                        continue
                elif isinstance(data_str, datetime):
                    data = data_str
                else:
                    continue

                if data.tzinfo:
                    data = data.replace(tzinfo=None)

                if data < cutoff:
                    continue

            categoria = d.get('categoria', 'Outros')
            descricao = d.get('descricao', '').lower()
            expense_id = d.get('id')
            valor = d.get('valor', 0)

            vocab = category_vocab.get(categoria, set())
            if not vocab or len(vocab) < 5:
                continue

            # Check how many words are new
            desc_words = set(descricao.split())
            new_words = desc_words - vocab

            if len(new_words) > len(desc_words) * 0.7 and len(desc_words) >= 2:
                anomalies.append(DetectedAnomaly(
                    tipo=AnomalyType.DESCRICAO_INCOMUM.value,
                    severidade=Severity.BAIXA.value,
                    descricao=f"Descricao incomum em {categoria}: '{d.get('descricao', '')}' (R$ {valor:.2f})",
                    expense_id=expense_id,
                    categoria=categoria,
                    valor_real=valor
                ))

        return anomalies

    def _normalize_description(self, desc: str) -> str:
        """Normalize description for grouping"""
        # Remove common variations (numbers, dates)
        import re
        normalized = re.sub(r'\d+', '', desc)
        normalized = re.sub(r'\s+', ' ', normalized)
        return normalized.strip()

    def _enrich_with_ai_insights(
        self,
        anomalies: List[DetectedAnomaly],
        category_stats: Dict[str, CategoryStats]
    ) -> List[DetectedAnomaly]:
        """Enrich anomalies with AI-generated insights"""
        if not self.client or not anomalies:
            return anomalies

        # Prepare context for AI
        anomalies_data = [a.to_dict() for a in anomalies]
        stats_summary = {
            cat: {
                "media": s.media,
                "desvio_padrao": s.desvio_padrao,
                "quantidade": s.quantidade,
                "total": s.total_gastos
            }
            for cat, s in category_stats.items()
        }

        prompt = f"""
        Voce e um analista financeiro pessoal. Analise as seguintes anomalias de gastos detectadas
        e melhore as descricoes para serem mais claras e acionaveis para o usuario.

        Anomalias detectadas:
        {json.dumps(anomalias_data, indent=2, ensure_ascii=False)}

        Estatisticas por categoria:
        {json.dumps(stats_summary, indent=2, ensure_ascii=False)}

        Para cada anomalia, retorne uma versao melhorada da descricao que:
        1. Seja em portugues brasileiro claro
        2. Explique o impacto financeiro
        3. Sugira uma acao quando apropriado
        4. Seja concisa (max 2 frases)

        Retorne APENAS um JSON valido com a estrutura:
        {{
            "descricoes": [
                {{"indice": 0, "descricao_melhorada": "..."}},
                ...
            ]
        }}
        """

        try:
            response = self.client.messages.create(
                model=self.AI_MODEL,
                max_tokens=self.MAX_TOKENS,
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = ""
            for block in response.content:
                if block.type == "text":
                    result_text = block.text
                    break

            result = json.loads(result_text)

            for item in result.get("descricoes", []):
                idx = item.get("indice")
                nova_descricao = item.get("descricao_melhorada")
                if idx is not None and 0 <= idx < len(anomalies) and nova_descricao:
                    anomalies[idx].descricao = nova_descricao

        except Exception as e:
            print(f"Erro ao enriquecer anomalias com IA: {e}")

        return anomalies

    def get_spending_summary(
        self,
        despesas: List[Dict[str, Any]],
        dias: int = 90
    ) -> Dict[str, Any]:
        """
        Get a summary of spending patterns for the user.

        Args:
            despesas: List of expense dictionaries
            dias: Number of days to analyze

        Returns:
            Summary with statistics and patterns
        """
        if not despesas:
            return {
                "total_gastos": 0,
                "media_diaria": 0,
                "categorias": {},
                "tendencia": "estavel"
            }

        cutoff_date = datetime.utcnow() - timedelta(days=dias)
        despesas_periodo = self._filter_by_date(despesas, cutoff_date)

        if not despesas_periodo:
            return {
                "total_gastos": 0,
                "media_diaria": 0,
                "categorias": {},
                "tendencia": "estavel"
            }

        category_stats = self._build_category_stats(despesas_periodo)
        weekly_spending = self._build_weekly_spending(despesas_periodo)

        total = sum(d.get('valor', 0) for d in despesas_periodo)
        media_diaria = total / dias

        # Determine trend
        if len(weekly_spending) >= 4:
            recent = sum(w.total for w in weekly_spending[-2:]) / 2
            previous = sum(w.total for w in weekly_spending[-4:-2]) / 2 if len(weekly_spending) >= 4 else recent

            if recent > previous * 1.2:
                tendencia = "aumentando"
            elif recent < previous * 0.8:
                tendencia = "diminuindo"
            else:
                tendencia = "estavel"
        else:
            tendencia = "estavel"

        return {
            "total_gastos": total,
            "media_diaria": media_diaria,
            "categorias": {
                cat: {
                    "total": s.total_gastos,
                    "media": s.media,
                    "quantidade": s.quantidade
                }
                for cat, s in category_stats.items()
            },
            "tendencia": tendencia,
            "periodo_dias": dias
        }

    def generate_ai_report(
        self,
        despesas: List[Dict[str, Any]],
        anomalies: List[DetectedAnomaly],
        dias: int = 90
    ) -> str:
        """
        Generate a comprehensive AI-powered spending report.

        Args:
            despesas: List of expense dictionaries
            anomalies: List of detected anomalies
            dias: Analysis period

        Returns:
            Human-readable report in Portuguese
        """
        if not self.client:
            return self._generate_mock_report(despesas, anomalies)

        summary = self.get_spending_summary(despesas, dias)
        anomalies_data = [a.to_dict() for a in anomalies]

        prompt = f"""
        Voce e um consultor financeiro pessoal experiente. Crie um relatorio conciso
        sobre os gastos do usuario nos ultimos {dias} dias.

        Resumo de gastos:
        {json.dumps(summary, indent=2, ensure_ascii=False)}

        Anomalias detectadas:
        {json.dumps(anomalies_data, indent=2, ensure_ascii=False)}

        Crie um relatorio em portugues brasileiro que:
        1. Resume a situacao financeira em 2-3 frases
        2. Destaque as principais preocupacoes (se houver)
        3. De 2-3 recomendacoes praticas
        4. Seja encorajador mas realista

        Formato: Texto corrido, maximo 200 palavras.
        """

        try:
            response = self.client.messages.create(
                model=self.AI_MODEL,
                max_tokens=self.MAX_TOKENS,
                messages=[{"role": "user", "content": prompt}]
            )

            for block in response.content:
                if block.type == "text":
                    return block.text

        except Exception as e:
            print(f"Erro ao gerar relatorio: {e}")

        return self._generate_mock_report(despesas, anomalies)

    def _generate_mock_report(
        self,
        despesas: List[Dict[str, Any]],
        anomalies: List[DetectedAnomaly]
    ) -> str:
        """Generate a basic report when AI is unavailable"""
        summary = self.get_spending_summary(despesas)

        report = f"Resumo de Gastos\n\n"
        report += f"Total gasto: R$ {summary['total_gastos']:.2f}\n"
        report += f"Media diaria: R$ {summary['media_diaria']:.2f}\n"
        report += f"Tendencia: {summary['tendencia']}\n\n"

        if anomalies:
            report += f"Foram detectadas {len(anomalies)} anomalias:\n"
            for a in anomalies[:3]:  # Top 3
                report += f"- {a.descricao}\n"
        else:
            report += "Nenhuma anomalia significativa detectada.\n"

        return report
