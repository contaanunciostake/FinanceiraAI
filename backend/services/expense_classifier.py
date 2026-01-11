"""
Expense Classifier Service
Classifies expenses using Claude Haiku for fast and cost-effective AI classification.
"""

import anthropic
import os
import json
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum


class ExpenseCategory(Enum):
    """Expense categories in Portuguese"""
    ALIMENTACAO = "alimentacao"
    TRANSPORTE = "transporte"
    LAZER = "lazer"
    SAUDE = "saude"
    MORADIA = "moradia"
    EDUCACAO = "educacao"
    INVESTIMENTO = "investimento"
    ASSINATURAS = "assinaturas"
    OUTROS = "outros"


@dataclass
class ClassificationResult:
    """Result of expense classification"""
    categoria: str
    subcategoria: Optional[str] = None
    confianca: float = 0.0  # 0-1 confidence score
    recorrente: bool = False
    frequencia_sugerida: Optional[str] = None  # mensal, semanal, anual
    tipo_sugerido: str = "variavel"  # fixa, variavel, investimento
    tags: List[str] = field(default_factory=list)
    justificativa: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "categoria": self.categoria,
            "subcategoria": self.subcategoria,
            "confianca": self.confianca,
            "recorrente": self.recorrente,
            "frequencia_sugerida": self.frequencia_sugerida,
            "tipo_sugerido": self.tipo_sugerido,
            "tags": self.tags,
            "justificativa": self.justificativa
        }


@dataclass
class CacheEntry:
    """Cache entry for classification results"""
    result: ClassificationResult
    created_at: datetime
    ttl_seconds: int = 86400  # 24 hours default

    def is_valid(self) -> bool:
        return datetime.now() < self.created_at + timedelta(seconds=self.ttl_seconds)


class ExpenseClassifier:
    """
    AI-powered expense classifier using Claude Haiku for fast classification.

    Features:
    - Automatic category detection
    - Recurrence detection
    - Subcategory suggestions
    - Confidence scoring
    - Response caching
    """

    # Use Haiku for fast, cheap classification
    MODEL = "claude-3-5-haiku-20241022"
    MAX_TOKENS = 1024

    # Valid categories
    CATEGORIES = [
        "alimentacao",
        "transporte",
        "lazer",
        "saude",
        "moradia",
        "educacao",
        "investimento",
        "assinaturas",
        "outros"
    ]

    # Subcategories mapping
    SUBCATEGORIES = {
        "alimentacao": ["restaurante", "supermercado", "delivery", "lanche", "cafe", "padaria"],
        "transporte": ["combustivel", "uber/99", "transporte_publico", "estacionamento", "manutencao_veiculo", "pedagio"],
        "lazer": ["streaming", "jogos", "viagem", "eventos", "hobbies", "esportes"],
        "saude": ["farmacia", "consulta_medica", "plano_saude", "academia", "exames", "terapia"],
        "moradia": ["aluguel", "condominio", "energia", "agua", "gas", "internet", "manutencao"],
        "educacao": ["cursos_online", "livros", "mensalidade_escolar", "material_didatico", "idiomas"],
        "investimento": ["aporte_investimento", "previdencia", "poupanca"],
        "assinaturas": ["software", "plataformas", "clubes", "jornais_revistas"],
        "outros": ["presentes", "doacoes", "taxas_bancarias", "impostos", "diversos"]
    }

    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY_BASE = 0.5

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None
            print("[ExpenseClassifier] ANTHROPIC_API_KEY nao configurada - usando classificacao baseada em regras")

        # Simple in-memory cache
        self._cache: Dict[str, CacheEntry] = {}

    def _generate_cache_key(self, descricao: str, valor: float) -> str:
        """Generate cache key from description and value"""
        content = f"{descricao.lower().strip()}:{valor:.2f}"
        return hashlib.sha256(content.encode()).hexdigest()

    def _get_cached(self, descricao: str, valor: float) -> Optional[ClassificationResult]:
        """Get cached classification if valid"""
        key = self._generate_cache_key(descricao, valor)
        entry = self._cache.get(key)

        if entry and entry.is_valid():
            return entry.result
        elif entry:
            del self._cache[key]
        return None

    def _set_cache(self, descricao: str, valor: float, result: ClassificationResult) -> None:
        """Cache classification result"""
        key = self._generate_cache_key(descricao, valor)
        self._cache[key] = CacheEntry(
            result=result,
            created_at=datetime.now()
        )

    def classify(
        self,
        descricao: str,
        valor: float,
        data: Optional[datetime] = None,
        origem: Optional[str] = None,
        historico_usuario: Optional[List[Dict[str, Any]]] = None
    ) -> ClassificationResult:
        """
        Classify an expense using AI.

        Args:
            descricao: Expense description
            valor: Expense value
            data: Date of expense (optional)
            origem: Origin of expense - manual, mercadopago, etc (optional)
            historico_usuario: User's expense history for pattern detection (optional)

        Returns:
            ClassificationResult with category, subcategory, confidence, and more
        """
        # Check cache first
        cached = self._get_cached(descricao, valor)
        if cached:
            return cached

        # If no API client, use rule-based classification
        if not self.client:
            result = self._classify_with_rules(descricao, valor)
            self._set_cache(descricao, valor, result)
            return result

        # Build context for AI
        context_parts = []
        if data:
            context_parts.append(f"Data: {data.strftime('%d/%m/%Y %H:%M')}")
        if origem:
            context_parts.append(f"Origem: {origem}")
        if historico_usuario:
            # Include recent similar expenses for pattern detection
            similar = self._find_similar_expenses(descricao, historico_usuario)
            if similar:
                context_parts.append(f"Despesas similares anteriores: {json.dumps(similar, ensure_ascii=False)}")

        context = "\n".join(context_parts) if context_parts else "Sem contexto adicional"

        prompt = f"""Voce e um classificador de despesas financeiras. Analise a despesa abaixo e classifique-a.

DESPESA:
- Descricao: {descricao}
- Valor: R$ {valor:.2f}
- Contexto: {context}

CATEGORIAS VALIDAS: {', '.join(self.CATEGORIES)}

SUBCATEGORIAS POR CATEGORIA:
{json.dumps(self.SUBCATEGORIES, indent=2, ensure_ascii=False)}

Retorne APENAS um JSON valido (sem markdown, sem explicacao) com:
{{
    "categoria": "uma das categorias validas",
    "subcategoria": "subcategoria mais apropriada ou null",
    "confianca": numero de 0 a 1 (ex: 0.95),
    "recorrente": true/false se parece ser despesa recorrente,
    "frequencia_sugerida": "mensal/semanal/anual/null" se recorrente,
    "tipo_sugerido": "fixa/variavel/investimento",
    "tags": ["lista", "de", "tags", "relevantes"],
    "justificativa": "breve explicacao da classificacao"
}}"""

        try:
            import time
            last_error = None

            for attempt in range(self.MAX_RETRIES):
                try:
                    response = self.client.messages.create(
                        model=self.MODEL,
                        max_tokens=self.MAX_TOKENS,
                        messages=[{"role": "user", "content": prompt}]
                    )

                    result_text = response.content[0].text
                    result_dict = json.loads(result_text)

                    # Validate category
                    if result_dict.get("categoria") not in self.CATEGORIES:
                        result_dict["categoria"] = "outros"

                    result = ClassificationResult(
                        categoria=result_dict.get("categoria", "outros"),
                        subcategoria=result_dict.get("subcategoria"),
                        confianca=float(result_dict.get("confianca", 0.5)),
                        recorrente=bool(result_dict.get("recorrente", False)),
                        frequencia_sugerida=result_dict.get("frequencia_sugerida"),
                        tipo_sugerido=result_dict.get("tipo_sugerido", "variavel"),
                        tags=result_dict.get("tags", []),
                        justificativa=result_dict.get("justificativa", "")
                    )

                    self._set_cache(descricao, valor, result)
                    return result

                except anthropic.RateLimitError as e:
                    last_error = e
                    wait_time = self.RETRY_DELAY_BASE * (2 ** attempt)
                    time.sleep(wait_time)

                except anthropic.APIConnectionError as e:
                    last_error = e
                    wait_time = self.RETRY_DELAY_BASE * (2 ** attempt)
                    time.sleep(wait_time)

            # If all retries failed, use rule-based
            print(f"[ExpenseClassifier] API falhou apos {self.MAX_RETRIES} tentativas: {last_error}")
            return self._classify_with_rules(descricao, valor)

        except json.JSONDecodeError as e:
            print(f"[ExpenseClassifier] Erro ao parsear JSON: {e}")
            return self._classify_with_rules(descricao, valor)
        except Exception as e:
            print(f"[ExpenseClassifier] Erro na classificacao: {e}")
            return self._classify_with_rules(descricao, valor)

    def classify_batch(
        self,
        despesas: List[Dict[str, Any]],
        historico_usuario: Optional[List[Dict[str, Any]]] = None
    ) -> List[ClassificationResult]:
        """
        Classify multiple expenses in batch.
        More efficient for bulk classification.

        Args:
            despesas: List of dicts with 'descricao', 'valor', 'data' (optional), 'origem' (optional)
            historico_usuario: User's expense history for pattern detection

        Returns:
            List of ClassificationResult objects
        """
        if not despesas:
            return []

        # If no API client or small batch, classify individually
        if not self.client or len(despesas) <= 3:
            return [
                self.classify(
                    d.get("descricao", ""),
                    d.get("valor", 0),
                    d.get("data"),
                    d.get("origem"),
                    historico_usuario
                )
                for d in despesas
            ]

        # For larger batches, use a single API call
        despesas_texto = "\n".join([
            f"{i+1}. Descricao: {d.get('descricao', 'N/A')} | Valor: R$ {d.get('valor', 0):.2f}"
            for i, d in enumerate(despesas)
        ])

        prompt = f"""Voce e um classificador de despesas financeiras. Analise TODAS as despesas abaixo e classifique cada uma.

DESPESAS:
{despesas_texto}

CATEGORIAS VALIDAS: {', '.join(self.CATEGORIES)}

Retorne APENAS um JSON array valido (sem markdown) com um objeto para cada despesa, na mesma ordem:
[
    {{
        "categoria": "categoria",
        "subcategoria": "subcategoria ou null",
        "confianca": 0.0-1.0,
        "recorrente": true/false,
        "frequencia_sugerida": "mensal/semanal/anual/null",
        "tipo_sugerido": "fixa/variavel/investimento",
        "tags": ["tags"],
        "justificativa": "breve explicacao"
    }},
    ...
]"""

        try:
            response = self.client.messages.create(
                model=self.MODEL,
                max_tokens=4096,  # Larger for batch
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = response.content[0].text
            results_list = json.loads(result_text)

            results = []
            for i, result_dict in enumerate(results_list):
                if result_dict.get("categoria") not in self.CATEGORIES:
                    result_dict["categoria"] = "outros"

                result = ClassificationResult(
                    categoria=result_dict.get("categoria", "outros"),
                    subcategoria=result_dict.get("subcategoria"),
                    confianca=float(result_dict.get("confianca", 0.5)),
                    recorrente=bool(result_dict.get("recorrente", False)),
                    frequencia_sugerida=result_dict.get("frequencia_sugerida"),
                    tipo_sugerido=result_dict.get("tipo_sugerido", "variavel"),
                    tags=result_dict.get("tags", []),
                    justificativa=result_dict.get("justificativa", "")
                )
                results.append(result)

                # Cache each result
                if i < len(despesas):
                    self._set_cache(
                        despesas[i].get("descricao", ""),
                        despesas[i].get("valor", 0),
                        result
                    )

            return results

        except Exception as e:
            print(f"[ExpenseClassifier] Erro na classificacao em batch: {e}")
            # Fallback to individual classification with rules
            return [
                self._classify_with_rules(d.get("descricao", ""), d.get("valor", 0))
                for d in despesas
            ]

    def _classify_with_rules(self, descricao: str, valor: float) -> ClassificationResult:
        """
        Rule-based fallback classification when AI is not available.
        Uses keyword matching similar to MercadoPagoMonitor.
        """
        descricao_lower = descricao.lower() if descricao else ""

        # Category keyword mapping
        category_keywords = {
            'alimentacao': [
                'ifood', 'restaurante', 'mercado', 'padaria', 'lanche', 'pizza',
                'burger', 'cafe', 'rappi', 'supermercado', 'hortifruti', 'acougue',
                'feira', 'comida', 'almoco', 'jantar', 'refeicao', 'sushi',
                'hamburguer', 'churrascaria', 'pizzaria', 'mc donalds', 'mcdonalds',
                'burger king', 'subway', 'starbucks', 'spoleto', 'outback',
                'zaffari', 'carrefour', 'pao de acucar', 'extra', 'assai'
            ],
            'transporte': [
                'uber', 'gas', 'combustivel', '99', 'estacionamento', 'taxi',
                'posto', 'gasolina', 'onibus', 'metro', 'passagem', 'pedagio',
                'ipva', 'multa', 'manutencao', 'oficina', 'pneu', 'oleo',
                'lavagem', 'automovel', 'carro', 'moto', 'bicicleta', 'aluguel carro',
                'cabify', 'shell', 'br', 'petrobras', 'ipiranga'
            ],
            'lazer': [
                'netflix', 'spotify', 'cinema', 'bar', 'show', 'teatro',
                'amazon prime', 'disney', 'hbo', 'game', 'playstation', 'xbox',
                'steam', 'viagem', 'hotel', 'airbnb', 'booking', 'ingresso',
                'parque', 'museu', 'festa', 'balada', 'clube', 'beach', 'praia',
                'crunchyroll', 'twitch', 'youtube premium', 'deezer', 'apple music',
                'globoplay', 'paramount', 'star+'
            ],
            'saude': [
                'farmacia', 'medico', 'consulta', 'exame', 'hospital', 'clinica',
                'drogaria', 'remedio', 'academia', 'smartfit', 'bluefit',
                'dentista', 'fisioterapia', 'psicolog', 'terapia', 'laboratorio',
                'unimed', 'amil', 'bradesco saude', 'sulamerica', 'plano saude',
                'drogasil', 'droga raia', 'pague menos', 'panvel', 'ultrafarma'
            ],
            'moradia': [
                'aluguel', 'condominio', 'luz', 'agua', 'internet', 'celular',
                'telefone', 'energia', 'gas', 'cpfl', 'enel', 'sabesp', 'copasa',
                'cemig', 'eletropaulo', 'vivo', 'claro', 'tim', 'oi', 'net',
                'iptu', 'seguro residencial', 'faxina', 'diarista', 'porteiro'
            ],
            'educacao': [
                'curso', 'livro', 'escola', 'faculdade', 'udemy', 'alura',
                'mensalidade', 'coursera', 'domestika', 'skillshare', 'linkedin learning',
                'duolingo', 'babbel', 'wise up', 'cultura inglesa', 'fisk',
                'material escolar', 'apostila', 'kindle', 'saraiva', 'livraria'
            ],
            'assinaturas': [
                'assinatura', 'subscription', 'plano', 'mensalidade',
                'github', 'notion', 'slack', 'zoom', 'dropbox', 'icloud',
                'google one', 'microsoft 365', 'adobe', 'canva', 'figma',
                'chatgpt', 'openai', 'anthropic', 'aws', 'azure', 'heroku',
                'vercel', 'netlify', 'digital ocean'
            ],
            'investimento': [
                'investimento', 'aporte', 'aplicacao', 'tesouro', 'cdb',
                'lci', 'lca', 'fundo', 'acao', 'fii', 'criptomoeda', 'bitcoin',
                'ethereum', 'nuinvest', 'xp', 'rico', 'clear', 'btg',
                'binance', 'mercado bitcoin', 'previdencia', 'poupanca'
            ]
        }

        # Subcategory detection
        subcategory_keywords = {
            'restaurante': ['restaurante', 'churrascaria', 'pizzaria', 'sushi', 'outback', 'spoleto'],
            'supermercado': ['mercado', 'supermercado', 'carrefour', 'pao de acucar', 'extra', 'assai', 'zaffari'],
            'delivery': ['ifood', 'rappi', 'uber eats', 'delivery'],
            'combustivel': ['posto', 'gasolina', 'combustivel', 'shell', 'br', 'petrobras', 'ipiranga'],
            'uber/99': ['uber', '99', 'cabify', 'taxi'],
            'streaming': ['netflix', 'spotify', 'disney', 'hbo', 'amazon prime', 'globoplay', 'paramount', 'star+', 'youtube premium', 'crunchyroll'],
            'academia': ['academia', 'smartfit', 'bluefit', 'gympass'],
            'farmacia': ['farmacia', 'drogaria', 'drogasil', 'droga raia', 'pague menos', 'panvel'],
            'energia': ['luz', 'energia', 'cpfl', 'enel', 'cemig', 'eletropaulo'],
            'internet': ['internet', 'net', 'vivo fibra', 'claro fibra'],
            'cursos_online': ['udemy', 'alura', 'coursera', 'domestika', 'skillshare']
        }

        # Recurrence indicators
        recurrence_keywords = ['mensal', 'mensalidade', 'assinatura', 'subscription', 'plano', 'parcela']

        # Detect category
        detected_category = 'outros'
        max_matches = 0
        matched_keywords = []

        for categoria, keywords in category_keywords.items():
            matches = sum(1 for kw in keywords if kw in descricao_lower)
            if matches > max_matches:
                max_matches = matches
                detected_category = categoria
                matched_keywords = [kw for kw in keywords if kw in descricao_lower]

        # Detect subcategory
        detected_subcategory = None
        for subcategoria, keywords in subcategory_keywords.items():
            if any(kw in descricao_lower for kw in keywords):
                detected_subcategory = subcategoria
                break

        # Detect recurrence
        is_recurrent = any(kw in descricao_lower for kw in recurrence_keywords)

        # Determine expense type
        tipo = "variavel"
        if detected_category == "investimento":
            tipo = "investimento"
        elif is_recurrent or detected_category in ["moradia", "assinaturas"]:
            tipo = "fixa"

        # Calculate confidence based on keyword matches
        confidence = min(0.3 + (max_matches * 0.15), 0.85)  # Max 0.85 for rule-based

        return ClassificationResult(
            categoria=detected_category,
            subcategoria=detected_subcategory,
            confianca=confidence,
            recorrente=is_recurrent,
            frequencia_sugerida="mensal" if is_recurrent else None,
            tipo_sugerido=tipo,
            tags=matched_keywords[:5],  # Max 5 tags
            justificativa=f"Classificado por palavras-chave: {', '.join(matched_keywords[:3])}" if matched_keywords else "Classificacao padrao"
        )

    def _find_similar_expenses(
        self,
        descricao: str,
        historico: List[Dict[str, Any]],
        max_similar: int = 3
    ) -> List[Dict[str, Any]]:
        """Find similar expenses from history for pattern detection"""
        if not historico:
            return []

        descricao_words = set(descricao.lower().split())
        similar = []

        for expense in historico:
            exp_desc = expense.get("descricao", "").lower()
            exp_words = set(exp_desc.split())

            # Calculate simple word overlap
            overlap = len(descricao_words & exp_words)
            if overlap >= 2:
                similar.append({
                    "descricao": expense.get("descricao"),
                    "categoria": expense.get("categoria"),
                    "valor": expense.get("valor"),
                    "overlap": overlap
                })

        # Sort by overlap and return top matches
        similar.sort(key=lambda x: x["overlap"], reverse=True)
        return similar[:max_similar]

    def get_categories(self) -> List[str]:
        """Return list of valid categories"""
        return self.CATEGORIES.copy()

    def get_subcategories(self, categoria: str) -> List[str]:
        """Return subcategories for a given category"""
        return self.SUBCATEGORIES.get(categoria, [])

    def clear_cache(self) -> int:
        """Clear cache and return number of entries cleared"""
        count = len(self._cache)
        self._cache.clear()
        return count

    def cleanup_expired_cache(self) -> int:
        """Remove expired cache entries"""
        expired_keys = [k for k, v in self._cache.items() if not v.is_valid()]
        for key in expired_keys:
            del self._cache[key]
        return len(expired_keys)
