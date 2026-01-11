import anthropic
import os
import json
import time
import hashlib
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum
from functools import wraps
from datetime import datetime, timedelta
from dataclasses import dataclass, field

# Import recommendation tracker for feedback loop integration
try:
    from services.recommendation_tracker import recommendation_tracker
    TRACKER_AVAILABLE = True
except ImportError:
    TRACKER_AVAILABLE = False
    recommendation_tracker = None


class ModelTier(Enum):
    """Model tiers for different task complexities"""
    OPUS = "claude-opus-4-5-20251101"  # Complex investment analysis
    SONNET = "claude-sonnet-4-20250514"  # Quick responses
    HAIKU = "claude-3-5-haiku-20241022"  # Classifications and simple tasks


class TaskType(Enum):
    """Types of financial tasks"""
    COMPLEX_ANALYSIS = "complex_analysis"  # Deep investment analysis
    PORTFOLIO_OPTIMIZATION = "portfolio_optimization"  # Portfolio calculations
    QUICK_RESPONSE = "quick_response"  # Daily tips, simple queries
    CLASSIFICATION = "classification"  # Risk classification, categorization
    INVESTMENT_SUGGESTION = "investment_suggestion"  # Investment recommendations


@dataclass
class TokenUsage:
    """Track token usage across requests"""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    model: str = ""
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_creation_tokens": self.cache_creation_tokens,
            "model": self.model,
            "timestamp": self.timestamp.isoformat(),
            "total_tokens": self.input_tokens + self.output_tokens
        }


@dataclass
class CacheEntry:
    """Cache entry for responses"""
    response: Any
    created_at: datetime
    ttl_seconds: int = 3600  # 1 hour default

    def is_valid(self) -> bool:
        return datetime.now() < self.created_at + timedelta(seconds=self.ttl_seconds)


class ResponseCache:
    """Simple in-memory cache for API responses"""

    def __init__(self, default_ttl: int = 3600):
        self._cache: Dict[str, CacheEntry] = {}
        self._default_ttl = default_ttl

    def _generate_key(self, prompt: str, model: str) -> str:
        """Generate a cache key from prompt and model"""
        content = f"{model}:{prompt}"
        return hashlib.sha256(content.encode()).hexdigest()

    def get(self, prompt: str, model: str) -> Optional[Any]:
        """Get cached response if valid"""
        key = self._generate_key(prompt, model)
        entry = self._cache.get(key)

        if entry and entry.is_valid():
            return entry.response
        elif entry:
            # Remove expired entry
            del self._cache[key]
        return None

    def set(self, prompt: str, model: str, response: Any, ttl: Optional[int] = None) -> None:
        """Cache a response"""
        key = self._generate_key(prompt, model)
        self._cache[key] = CacheEntry(
            response=response,
            created_at=datetime.now(),
            ttl_seconds=ttl or self._default_ttl
        )

    def clear(self) -> None:
        """Clear all cached entries"""
        self._cache.clear()

    def cleanup_expired(self) -> int:
        """Remove expired entries and return count removed"""
        expired_keys = [k for k, v in self._cache.items() if not v.is_valid()]
        for key in expired_keys:
            del self._cache[key]
        return len(expired_keys)


class ClaudeInvestmentAdvisor:
    """AI-powered investment advisor using Claude models with intelligent routing"""

    # Model selection based on task complexity
    MODEL_ROUTING = {
        TaskType.COMPLEX_ANALYSIS: ModelTier.OPUS,
        TaskType.PORTFOLIO_OPTIMIZATION: ModelTier.OPUS,
        TaskType.INVESTMENT_SUGGESTION: ModelTier.SONNET,
        TaskType.QUICK_RESPONSE: ModelTier.SONNET,
        TaskType.CLASSIFICATION: ModelTier.HAIKU,
    }

    # Max tokens per model tier
    MAX_TOKENS = {
        ModelTier.OPUS: 16000,
        ModelTier.SONNET: 8192,
        ModelTier.HAIKU: 4096,
    }

    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY_BASE = 1.0  # seconds

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

        # Initialize cache and usage tracking
        self._cache = ResponseCache(default_ttl=3600)
        self._usage_history: List[TokenUsage] = []
        self._total_usage = TokenUsage()

        # Feedback loop integration
        self._tracker_enabled = TRACKER_AVAILABLE
        self._accuracy_context: Optional[Dict[str, Any]] = None
        self._last_accuracy_fetch: Optional[datetime] = None
        self._accuracy_cache_ttl = 300  # 5 minutes

    def _get_accuracy_context(self, tipo: str) -> Dict[str, Any]:
        """
        Get historical accuracy context for including in prompts.
        Caches the result for performance.
        """
        if not self._tracker_enabled or not recommendation_tracker:
            return {}

        # Check if we need to refresh the accuracy context
        now = datetime.now()
        if (self._accuracy_context is None or
            self._last_accuracy_fetch is None or
            (now - self._last_accuracy_fetch).total_seconds() > self._accuracy_cache_ttl):

            try:
                self._accuracy_context = {}
                for t in ['investimento', 'despesa', 'meta', 'geral']:
                    metrics = recommendation_tracker.calcular_acuracia(tipo=t)
                    if metrics.get('total_recomendacoes', 0) >= 10:
                        self._accuracy_context[t] = {
                            'taxa_acerto': metrics.get('taxa_acerto'),
                            'erro_medio': metrics.get('erro_medio'),
                            'utilidade_media': metrics.get('utilidade_media')
                        }
                self._last_accuracy_fetch = now
            except Exception as e:
                print(f"Erro ao buscar contexto de acuracia: {e}")
                self._accuracy_context = {}

        return self._accuracy_context.get(tipo, {})

    def _build_accuracy_prompt_context(self, tipo: str) -> str:
        """
        Build a prompt context string based on historical accuracy.
        This helps the model adjust its recommendations based on past performance.
        """
        accuracy = self._get_accuracy_context(tipo)
        if not accuracy:
            return ""

        taxa_acerto = accuracy.get('taxa_acerto', 0)
        erro_medio = accuracy.get('erro_medio')

        context_parts = []

        if taxa_acerto < 50:
            context_parts.append(
                "IMPORTANTE: Historicamente, as previsoes deste tipo tem taxa de acerto de "
                f"{taxa_acerto}%. Seja mais conservador nas estimativas e inclua mais ressalvas."
            )
        elif taxa_acerto >= 80:
            context_parts.append(
                f"As recomendacoes anteriores deste tipo tiveram taxa de acerto de {taxa_acerto}%. "
                "Mantenha a abordagem atual."
            )

        if erro_medio is not None and erro_medio > 5:
            context_parts.append(
                f"O erro medio nas previsoes anteriores foi de {erro_medio}%. "
                "Considere ampliar a margem de erro nas estimativas."
            )

        return "\n".join(context_parts) if context_parts else ""

    def _track_recommendation(
        self,
        user_id: Optional[int],
        tipo: str,
        conteudo: Dict[str, Any],
        modelo: str,
        prompt: Optional[str] = None,
        contexto: Optional[Dict[str, Any]] = None,
        confianca: Optional[float] = None
    ) -> Optional[int]:
        """
        Track a recommendation through the feedback loop system.
        Returns the recommendation ID if successful.
        """
        if not self._tracker_enabled or not recommendation_tracker or not user_id:
            return None

        try:
            rec = recommendation_tracker.registrar_recomendacao(
                user_id=user_id,
                tipo=tipo,
                conteudo=conteudo,
                modelo=modelo,
                prompt=prompt,
                contexto=contexto,
                confianca=confianca
            )
            return rec.id
        except Exception as e:
            print(f"Erro ao registrar recomendacao no tracker: {e}")
            return None

    def select_model(
        self,
        task_type: TaskType,
        complexity_score: Optional[int] = None,
        data_size: Optional[int] = None
    ) -> ModelTier:
        """
        Smart model selector that chooses the right model based on:
        - Task type
        - Complexity score (1-10)
        - Data size (for context-heavy requests)
        """
        base_model = self.MODEL_ROUTING.get(task_type, ModelTier.SONNET)

        # Upgrade model based on complexity
        if complexity_score is not None:
            if complexity_score >= 8 and base_model != ModelTier.OPUS:
                return ModelTier.OPUS
            elif complexity_score <= 3 and base_model == ModelTier.OPUS:
                return ModelTier.SONNET

        # Upgrade model for large data contexts
        if data_size is not None:
            if data_size > 10000:  # Large context
                return ModelTier.OPUS

        return base_model

    def _calculate_complexity(self, data: Dict[str, Any]) -> int:
        """Calculate complexity score based on data characteristics"""
        score = 5  # Base score

        # More data points = more complexity
        if isinstance(data, dict):
            num_fields = len(data)
            if num_fields > 20:
                score += 2
            elif num_fields > 10:
                score += 1

        # Nested structures increase complexity
        data_str = json.dumps(data, default=str)
        depth = data_str.count('{') + data_str.count('[')
        if depth > 10:
            score += 2
        elif depth > 5:
            score += 1

        return min(10, max(1, score))

    def _track_usage(self, response: Any, model: str) -> TokenUsage:
        """Track token usage from API response"""
        usage = TokenUsage(
            input_tokens=getattr(response.usage, 'input_tokens', 0),
            output_tokens=getattr(response.usage, 'output_tokens', 0),
            cache_read_tokens=getattr(response.usage, 'cache_read_input_tokens', 0),
            cache_creation_tokens=getattr(response.usage, 'cache_creation_input_tokens', 0),
            model=model,
            timestamp=datetime.now()
        )

        # Update totals
        self._total_usage.input_tokens += usage.input_tokens
        self._total_usage.output_tokens += usage.output_tokens
        self._total_usage.cache_read_tokens += usage.cache_read_tokens
        self._total_usage.cache_creation_tokens += usage.cache_creation_tokens

        # Keep history
        self._usage_history.append(usage)

        return usage

    def get_usage_stats(self) -> Dict[str, Any]:
        """Get token usage statistics"""
        return {
            "total": self._total_usage.to_dict(),
            "recent_requests": [u.to_dict() for u in self._usage_history[-10:]],
            "total_requests": len(self._usage_history)
        }

    def _call_api_with_retry(
        self,
        model: ModelTier,
        messages: List[Dict[str, str]],
        max_tokens: int,
        system: Optional[str] = None,
        use_extended_thinking: bool = False,
        thinking_budget: int = 10000
    ) -> Tuple[Any, TokenUsage]:
        """
        Make API call with retry logic and optional extended thinking.

        Extended thinking is used for complex financial decisions where
        the model needs to reason through multiple factors.
        """
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                kwargs = {
                    "model": model.value,
                    "max_tokens": max_tokens,
                    "messages": messages
                }

                if system:
                    kwargs["system"] = system

                # Add extended thinking for Opus on complex tasks
                if use_extended_thinking and model == ModelTier.OPUS:
                    kwargs["temperature"] = 1  # Required for extended thinking
                    kwargs["thinking"] = {
                        "type": "enabled",
                        "budget_tokens": thinking_budget
                    }

                response = self.client.messages.create(**kwargs)
                usage = self._track_usage(response, model.value)

                return response, usage

            except anthropic.RateLimitError as e:
                last_error = e
                wait_time = self.RETRY_DELAY_BASE * (2 ** attempt)
                print(f"Rate limited. Retrying in {wait_time}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(wait_time)

            except anthropic.APIConnectionError as e:
                last_error = e
                wait_time = self.RETRY_DELAY_BASE * (2 ** attempt)
                print(f"Connection error. Retrying in {wait_time}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(wait_time)

            except anthropic.APIStatusError as e:
                # Don't retry on client errors (4xx except 429)
                if 400 <= e.status_code < 500 and e.status_code != 429:
                    raise
                last_error = e
                wait_time = self.RETRY_DELAY_BASE * (2 ** attempt)
                print(f"API error {e.status_code}. Retrying in {wait_time}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(wait_time)

        raise last_error

    def _extract_response_text(self, response: Any) -> str:
        """Extract text from response, handling extended thinking responses"""
        for block in response.content:
            if block.type == "text":
                return block.text
        return ""

    def analisar_investimento(
        self,
        ticker: str,
        dados_mercado: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Analisa um ativo e retorna recomendacao usando modelo inteligente"""
        if not self.client:
            return self._resposta_mock(ticker)

        # Calculate complexity and select model
        complexity = self._calculate_complexity(dados_mercado)
        model = self.select_model(
            TaskType.COMPLEX_ANALYSIS if complexity >= 7 else TaskType.INVESTMENT_SUGGESTION,
            complexity_score=complexity,
            data_size=len(json.dumps(dados_mercado))
        )

        # Get accuracy context for feedback-informed prompts
        accuracy_context = self._build_accuracy_prompt_context('investimento')

        prompt = f"""
        Voce e um analista financeiro experiente. Analise o ativo {ticker} com os seguintes dados:

        {json.dumps(dados_mercado, indent=2, ensure_ascii=False)}

        {accuracy_context}

        Retorne APENAS um JSON valido (sem markdown) com a seguinte estrutura:
        {{
            "recomendacao": "COMPRAR" ou "MANTER" ou "VENDER",
            "score": numero de 1 a 10,
            "analise": "texto explicativo detalhado",
            "roi_estimado_12_meses": numero percentual,
            "riscos": ["lista", "de", "riscos"],
            "oportunidades": ["lista", "de", "oportunidades"]
        }}
        """

        # Check cache first
        cached = self._cache.get(prompt, model.value)
        if cached:
            return cached

        try:
            # Use extended thinking for complex analysis
            use_thinking = complexity >= 7 and model == ModelTier.OPUS

            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model],
                use_extended_thinking=use_thinking,
                thinking_budget=8000
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            # Calculate confidence score based on model and complexity
            confianca = min(1.0, (result.get('score', 5) / 10) * (1 if use_thinking else 0.9))

            # Track recommendation through feedback loop
            rec_id = self._track_recommendation(
                user_id=user_id,
                tipo='investimento',
                conteudo=result,
                modelo=model.value,
                prompt=prompt,
                contexto={'ticker': ticker, 'dados_mercado': dados_mercado},
                confianca=confianca
            )

            # Add metadata
            result["_metadata"] = {
                "model_used": model.value,
                "complexity_score": complexity,
                "extended_thinking": use_thinking,
                "tokens": usage.to_dict(),
                "recommendation_id": rec_id
            }

            # Cache successful response
            self._cache.set(prompt, model.value, result, ttl=1800)  # 30 min cache

            return result

        except json.JSONDecodeError as e:
            print(f"Erro ao parsear JSON da resposta: {e}")
            return self._resposta_mock(ticker)
        except Exception as e:
            print(f"Erro ao analisar investimento: {e}")
            return self._resposta_mock(ticker)

    def buscar_melhores_investimentos(
        self,
        perfil_risco: str,
        valor_disponivel: float,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Busca melhores investimentos para o perfil usando modelo adequado"""
        if not self.client:
            return self._sugestoes_mock(perfil_risco, valor_disponivel)

        # Select model based on value and profile complexity
        complexity = 6 if valor_disponivel > 100000 else 4
        model = self.select_model(TaskType.INVESTMENT_SUGGESTION, complexity_score=complexity)

        # Get accuracy context for feedback-informed prompts
        accuracy_context = self._build_accuracy_prompt_context('investimento')

        prompt = f"""
        Voce e um consultor financeiro. Com base no perfil de risco "{perfil_risco}" e
        valor disponivel de R$ {valor_disponivel:,.2f}, sugira os melhores investimentos.

        Considere:
        - Diversificacao entre renda fixa e variavel
        - FIIs para renda passiva
        - Acoes de valor e crescimento
        - Tesouro Direto para seguranca

        {accuracy_context}

        Retorne APENAS um JSON valido com:
        {{
            "sugestoes": [
                {{
                    "tipo": "ACAO/FII/RENDA_FIXA/TESOURO",
                    "ticker": "CODIGO",
                    "nome": "Nome do ativo",
                    "valor_sugerido": numero,
                    "percentual_carteira": numero,
                    "motivo": "explicacao"
                }}
            ],
            "estrategia": "explicacao geral da estrategia",
            "roi_esperado_anual": numero
        }}
        """

        # Check cache
        cached = self._cache.get(prompt, model.value)
        if cached:
            return cached

        try:
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model]
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            # Track recommendation
            rec_id = self._track_recommendation(
                user_id=user_id,
                tipo='investimento',
                conteudo=result,
                modelo=model.value,
                prompt=prompt,
                contexto={'perfil_risco': perfil_risco, 'valor_disponivel': valor_disponivel},
                confianca=0.8  # Standard confidence for suggestions
            )

            result["_metadata"] = {
                "model_used": model.value,
                "tokens": usage.to_dict(),
                "recommendation_id": rec_id
            }

            self._cache.set(prompt, model.value, result, ttl=3600)
            return result

        except json.JSONDecodeError as e:
            print(f"Erro ao parsear JSON da resposta: {e}")
            return self._sugestoes_mock(perfil_risco, valor_disponivel)
        except Exception as e:
            print(f"Erro ao buscar investimentos: {e}")
            return self._sugestoes_mock(perfil_risco, valor_disponivel)

    def calcular_carteira_ideal(
        self,
        patrimonio_total: float,
        objetivos: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Monta carteira diversificada ideal usando Opus para analise profunda"""
        if not self.client:
            return self._carteira_mock(patrimonio_total)

        # Portfolio optimization always uses Opus with extended thinking
        model = ModelTier.OPUS
        complexity = self._calculate_complexity(objetivos)

        # Get accuracy context for feedback-informed prompts
        accuracy_context = self._build_accuracy_prompt_context('investimento')

        prompt = f"""
        Monte uma carteira de investimentos ideal para:
        - Patrimonio total: R$ {patrimonio_total:,.2f}
        - Objetivos: {json.dumps(objetivos, ensure_ascii=False)}

        Considere diversificacao, perfil de risco implicito nos objetivos,
        horizonte temporal, e maximize o retorno ajustado ao risco.

        {accuracy_context}

        Retorne APENAS um JSON valido com:
        {{
            "alocacao": {{
                "renda_fixa": numero_percentual,
                "acoes": numero_percentual,
                "fiis": numero_percentual,
                "cripto": numero_percentual,
                "reserva_emergencia": numero_percentual
            }},
            "ativos_sugeridos": [
                {{
                    "tipo": "tipo",
                    "ticker": "codigo",
                    "nome": "nome",
                    "valor": numero,
                    "percentual": numero
                }}
            ],
            "projecao_5_anos": numero,
            "observacoes": "texto"
        }}
        """

        # Check cache
        cached = self._cache.get(prompt, model.value)
        if cached:
            return cached

        try:
            # Always use extended thinking for portfolio optimization
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model],
                use_extended_thinking=True,
                thinking_budget=12000
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            # Track recommendation
            rec_id = self._track_recommendation(
                user_id=user_id,
                tipo='investimento',
                conteudo=result,
                modelo=model.value,
                prompt=prompt,
                contexto={'patrimonio_total': patrimonio_total, 'objetivos': objetivos},
                confianca=0.9  # High confidence for Opus with extended thinking
            )

            result["_metadata"] = {
                "model_used": model.value,
                "complexity_score": complexity,
                "extended_thinking": True,
                "tokens": usage.to_dict(),
                "recommendation_id": rec_id
            }

            self._cache.set(prompt, model.value, result, ttl=7200)  # 2 hour cache
            return result

        except json.JSONDecodeError as e:
            print(f"Erro ao parsear JSON da resposta: {e}")
            return self._carteira_mock(patrimonio_total)
        except Exception as e:
            print(f"Erro ao calcular carteira: {e}")
            return self._carteira_mock(patrimonio_total)

    def gerar_dica_diaria(
        self,
        dados_usuario: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> str:
        """Gera uma dica personalizada usando Haiku para resposta rapida"""
        if not self.client:
            return "Diversifique seus investimentos entre renda fixa e variavel para reduzir riscos."

        # Quick response uses Sonnet for better quality
        model = self.select_model(TaskType.QUICK_RESPONSE)

        # Get accuracy context for tips
        accuracy_context = self._build_accuracy_prompt_context('geral')

        prompt = f"""
        Com base nos dados financeiros do usuario:
        {json.dumps(dados_usuario, ensure_ascii=False)}

        {accuracy_context}

        Gere UMA dica financeira curta (maximo 2 frases) e personalizada.
        Seja direto e pratico.
        """

        # Check cache
        cached = self._cache.get(prompt, model.value)
        if cached:
            return cached

        try:
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200
            )

            result = self._extract_response_text(response)

            # Track as 'geral' recommendation
            self._track_recommendation(
                user_id=user_id,
                tipo='geral',
                conteudo={'dica': result},
                modelo=model.value,
                prompt=prompt,
                contexto=dados_usuario,
                confianca=0.7
            )

            # Cache with shorter TTL for tips
            self._cache.set(prompt, model.value, result, ttl=3600)

            return result

        except Exception as e:
            print(f"Erro ao gerar dica: {e}")
            return "Diversifique seus investimentos entre renda fixa e variavel para reduzir riscos."

    def classificar_perfil_risco(self, respostas_questionario: Dict[str, Any]) -> Dict[str, Any]:
        """Classifica o perfil de risco do usuario usando Haiku (tarefa simples)"""
        if not self.client:
            return {
                "perfil": "moderado",
                "score": 5,
                "descricao": "Perfil moderado - equilibrio entre seguranca e rentabilidade"
            }

        # Classification uses Haiku for speed
        model = self.select_model(TaskType.CLASSIFICATION)

        prompt = f"""
        Analise as respostas do questionario de perfil de investidor:
        {json.dumps(respostas_questionario, ensure_ascii=False)}

        Retorne APENAS um JSON com:
        {{
            "perfil": "conservador" ou "moderado" ou "arrojado" ou "agressivo",
            "score": numero de 1 a 10 (1=muito conservador, 10=muito agressivo),
            "descricao": "breve descricao do perfil"
        }}
        """

        try:
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            result["_metadata"] = {
                "model_used": model.value,
                "tokens": usage.to_dict()
            }

            return result

        except Exception as e:
            print(f"Erro ao classificar perfil: {e}")
            return {
                "perfil": "moderado",
                "score": 5,
                "descricao": "Perfil moderado - equilibrio entre seguranca e rentabilidade"
            }

    def analisar_risco_carteira(self, carteira: List[Dict[str, Any]], cenarios_mercado: Dict[str, Any]) -> Dict[str, Any]:
        """Analise profunda de risco da carteira usando Opus com extended thinking"""
        if not self.client:
            return {
                "risco_geral": "medio",
                "var_95": 0.05,
                "cenarios": {},
                "recomendacoes": ["Diversificar mais a carteira"]
            }

        # Complex risk analysis uses Opus
        model = ModelTier.OPUS

        prompt = f"""
        Realize uma analise de risco completa para a carteira:
        {json.dumps(carteira, indent=2, ensure_ascii=False)}

        Considerando os cenarios de mercado:
        {json.dumps(cenarios_mercado, indent=2, ensure_ascii=False)}

        Retorne APENAS um JSON com:
        {{
            "risco_geral": "baixo/medio/alto/muito_alto",
            "var_95": numero (Value at Risk 95%),
            "volatilidade_estimada": numero percentual anual,
            "correlacao_ativos": "baixa/media/alta",
            "cenarios": {{
                "otimista": {{"retorno": numero, "probabilidade": numero}},
                "base": {{"retorno": numero, "probabilidade": numero}},
                "pessimista": {{"retorno": numero, "probabilidade": numero}}
            }},
            "pontos_fracos": ["lista de vulnerabilidades"],
            "recomendacoes": ["lista de acoes para mitigar risco"]
        }}
        """

        try:
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model],
                use_extended_thinking=True,
                thinking_budget=15000
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            result["_metadata"] = {
                "model_used": model.value,
                "extended_thinking": True,
                "tokens": usage.to_dict()
            }

            return result

        except Exception as e:
            print(f"Erro ao analisar risco: {e}")
            return {
                "risco_geral": "medio",
                "var_95": 0.05,
                "cenarios": {},
                "recomendacoes": ["Diversificar mais a carteira"]
            }

    def clear_cache(self) -> Dict[str, int]:
        """Clear the response cache"""
        expired = self._cache.cleanup_expired()
        self._cache.clear()
        return {"cleared": True, "expired_removed": expired}

    def _resposta_mock(self, ticker: str) -> Dict[str, Any]:
        """Resposta mock quando API nao esta disponivel"""
        return {
            "recomendacao": "MANTER",
            "score": 7,
            "analise": f"Analise automatica para {ticker}. Configure a API Claude para analises em tempo real.",
            "roi_estimado_12_meses": 12.5,
            "riscos": ["Volatilidade de mercado", "Risco setorial"],
            "oportunidades": ["Crescimento do setor", "Dividendos consistentes"]
        }

    def _sugestoes_mock(self, perfil_risco: str, valor: float) -> Dict[str, Any]:
        """Sugestoes mock"""
        return {
            "sugestoes": [
                {
                    "tipo": "FII",
                    "ticker": "HGLG11",
                    "nome": "CSHG Logistica",
                    "valor_sugerido": valor * 0.3,
                    "percentual_carteira": 30,
                    "motivo": "FII de logistica com bom dividend yield"
                },
                {
                    "tipo": "TESOURO",
                    "ticker": "SELIC2029",
                    "nome": "Tesouro Selic 2029",
                    "valor_sugerido": valor * 0.4,
                    "percentual_carteira": 40,
                    "motivo": "Seguranca e liquidez"
                },
                {
                    "tipo": "ACAO",
                    "ticker": "ITUB4",
                    "nome": "Itau Unibanco",
                    "valor_sugerido": valor * 0.3,
                    "percentual_carteira": 30,
                    "motivo": "Banco solido com bons dividendos"
                }
            ],
            "estrategia": "Carteira balanceada entre seguranca e crescimento",
            "roi_esperado_anual": 14.5
        }

    def _carteira_mock(self, patrimonio: float) -> Dict[str, Any]:
        """Carteira mock"""
        return {
            "alocacao": {
                "renda_fixa": 40,
                "acoes": 25,
                "fiis": 25,
                "cripto": 5,
                "reserva_emergencia": 5
            },
            "ativos_sugeridos": [
                {"tipo": "TESOURO", "ticker": "SELIC2029", "nome": "Tesouro Selic", "valor": patrimonio * 0.4, "percentual": 40},
                {"tipo": "ACAO", "ticker": "ITUB4", "nome": "Itau", "valor": patrimonio * 0.15, "percentual": 15},
                {"tipo": "ACAO", "ticker": "VALE3", "nome": "Vale", "valor": patrimonio * 0.1, "percentual": 10},
                {"tipo": "FII", "ticker": "HGLG11", "nome": "CSHG Log", "valor": patrimonio * 0.15, "percentual": 15},
                {"tipo": "FII", "ticker": "XPLG11", "nome": "XP Log", "valor": patrimonio * 0.1, "percentual": 10}
            ],
            "projecao_5_anos": patrimonio * 1.8,
            "observacoes": "Configure a API Claude para recomendacoes personalizadas em tempo real."
        }

    # ===== RAG Integration Methods =====

    def _get_rag_context(self, query: str, user_context: Optional[Dict[str, Any]] = None, top_k: int = 5) -> str:
        """
        Get enriched context from the RAG knowledge base.
        Returns an empty string if RAG is not available.
        """
        try:
            from services.financial_rag import get_knowledge_base
            kb = get_knowledge_base()
            return kb.enriquecer_prompt(query, user_context=user_context, top_k=top_k)
        except ImportError:
            print("RAG service not available - financial_rag module not found")
            return ""
        except Exception as e:
            print(f"Error getting RAG context: {e}")
            return ""

    def responder_pergunta_financeira(
        self,
        pergunta: str,
        user_context: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None,
        use_rag: bool = True
    ) -> Dict[str, Any]:
        """
        Answer a financial question using RAG to enrich the response with
        relevant Brazilian financial knowledge.

        Args:
            pergunta: User's question
            user_context: Additional context about the user (portfolio, goals, etc.)
            user_id: User ID for tracking recommendations
            use_rag: Whether to use RAG for context enrichment

        Returns:
            Dict with answer and metadata
        """
        if not self.client:
            return {
                "resposta": "Desculpe, o servico de IA nao esta disponivel no momento. "
                           "Por favor, tente novamente mais tarde.",
                "fontes": [],
                "rag_used": False
            }

        # Get RAG context if enabled
        rag_context = ""
        contextos_usados = []
        if use_rag:
            try:
                from services.financial_rag import get_knowledge_base
                kb = get_knowledge_base()

                # Get relevant context
                contextos_usados = kb.buscar_contexto(pergunta, top_k=5)
                rag_context = kb.enriquecer_prompt(pergunta, user_context=user_context, top_k=5)
            except Exception as e:
                print(f"RAG error: {e}")

        # Select model based on query complexity
        complexity = len(pergunta.split()) / 10  # Simple heuristic
        model = self.select_model(
            TaskType.QUICK_RESPONSE if complexity < 2 else TaskType.INVESTMENT_SUGGESTION,
            complexity_score=min(10, int(complexity * 2) + 3)
        )

        # Get accuracy context for feedback-informed prompts
        accuracy_context = self._build_accuracy_prompt_context('geral')

        # Build the prompt
        system_prompt = """Voce e um consultor financeiro especializado no mercado brasileiro.
Responda de forma clara, pratica e fundamentada.
Se houver contexto de conhecimento financeiro disponivel, use-o para enriquecer sua resposta.
Sempre mencione as fontes quando usar informacoes do contexto.
Responda em portugues brasileiro."""

        prompt = f"""
{rag_context}

{accuracy_context}

Por favor, responda a seguinte pergunta de forma clara e completa:
{pergunta}

Se voce usou informacoes do contexto financeiro fornecido, mencione as fontes relevantes.
"""

        # Check cache
        cache_key = f"pergunta:{pergunta}:{hash(str(user_context))}"
        cached = self._cache.get(cache_key, model.value)
        if cached:
            return cached

        try:
            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model],
                system=system_prompt
            )

            resposta = self._extract_response_text(response)

            # Extract sources from context
            fontes = []
            for ctx in contextos_usados:
                if ctx.get('relevancia', 0) >= 0.5:
                    fontes.append({
                        "categoria": ctx.get('categoria', ''),
                        "fonte": ctx.get('fonte', ''),
                        "relevancia": ctx.get('relevancia', 0)
                    })

            # Track recommendation
            rec_id = self._track_recommendation(
                user_id=user_id,
                tipo='geral',
                conteudo={"resposta": resposta, "fontes": fontes},
                modelo=model.value,
                prompt=prompt,
                contexto={"pergunta": pergunta, "user_context": user_context},
                confianca=0.85 if rag_context else 0.7
            )

            result = {
                "resposta": resposta,
                "fontes": fontes,
                "rag_used": bool(rag_context),
                "contextos_consultados": len(contextos_usados),
                "_metadata": {
                    "model_used": model.value,
                    "tokens": usage.to_dict(),
                    "recommendation_id": rec_id
                }
            }

            # Cache result
            self._cache.set(cache_key, model.value, result, ttl=1800)

            return result

        except Exception as e:
            print(f"Erro ao responder pergunta: {e}")
            return {
                "resposta": f"Desculpe, ocorreu um erro ao processar sua pergunta. "
                           f"Por favor, tente novamente ou reformule sua pergunta.",
                "fontes": [],
                "rag_used": False,
                "error": str(e)
            }

    def analisar_investimento_com_rag(
        self,
        ticker: str,
        dados_mercado: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Enhanced investment analysis using RAG for tax and regulatory context.
        Combines market data analysis with knowledge about Brazilian tax rules.
        """
        if not self.client:
            return self._resposta_mock(ticker)

        # Get RAG context about investment types and tax rules
        rag_query = f"imposto renda {dados_mercado.get('tipo', 'investimento')} tributacao"
        rag_context = self._get_rag_context(rag_query, top_k=3)

        # Calculate complexity and select model
        complexity = self._calculate_complexity(dados_mercado)
        model = self.select_model(
            TaskType.COMPLEX_ANALYSIS if complexity >= 7 else TaskType.INVESTMENT_SUGGESTION,
            complexity_score=complexity,
            data_size=len(json.dumps(dados_mercado))
        )

        # Get accuracy context
        accuracy_context = self._build_accuracy_prompt_context('investimento')

        prompt = f"""
        Voce e um analista financeiro experiente no mercado brasileiro.
        Analise o ativo {ticker} com os seguintes dados:

        {json.dumps(dados_mercado, indent=2, ensure_ascii=False)}

        {rag_context}

        {accuracy_context}

        Considere as regras tributarias brasileiras na sua analise.
        Se aplicavel, mencione:
        - Tributacao sobre ganhos
        - Possibilidades de isencao
        - Come-cotas (se for fundo)
        - IOF (se aplicavel)

        Retorne APENAS um JSON valido (sem markdown) com a seguinte estrutura:
        {{
            "recomendacao": "COMPRAR" ou "MANTER" ou "VENDER",
            "score": numero de 1 a 10,
            "analise": "texto explicativo detalhado",
            "roi_estimado_12_meses": numero percentual,
            "roi_liquido_estimado": numero percentual (apos impostos),
            "tributacao": {{
                "aliquota_aplicavel": numero percentual,
                "tipo_tributacao": "descricao",
                "isencoes_aplicaveis": ["lista de isencoes se houver"]
            }},
            "riscos": ["lista", "de", "riscos"],
            "oportunidades": ["lista", "de", "oportunidades"]
        }}
        """

        # Check cache
        cached = self._cache.get(prompt, model.value)
        if cached:
            return cached

        try:
            use_thinking = complexity >= 7 and model == ModelTier.OPUS

            response, usage = self._call_api_with_retry(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.MAX_TOKENS[model],
                use_extended_thinking=use_thinking,
                thinking_budget=8000
            )

            result_text = self._extract_response_text(response)
            result = json.loads(result_text)

            # Calculate confidence
            confianca = min(1.0, (result.get('score', 5) / 10) * (1 if use_thinking else 0.9))

            # Track recommendation
            rec_id = self._track_recommendation(
                user_id=user_id,
                tipo='investimento',
                conteudo=result,
                modelo=model.value,
                prompt=prompt,
                contexto={'ticker': ticker, 'dados_mercado': dados_mercado, 'rag_enhanced': True},
                confianca=confianca
            )

            result["_metadata"] = {
                "model_used": model.value,
                "complexity_score": complexity,
                "extended_thinking": use_thinking,
                "rag_enhanced": True,
                "tokens": usage.to_dict(),
                "recommendation_id": rec_id
            }

            self._cache.set(prompt, model.value, result, ttl=1800)
            return result

        except json.JSONDecodeError as e:
            print(f"Erro ao parsear JSON da resposta: {e}")
            return self._resposta_mock(ticker)
        except Exception as e:
            print(f"Erro ao analisar investimento com RAG: {e}")
            return self._resposta_mock(ticker)
