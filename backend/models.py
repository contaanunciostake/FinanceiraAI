from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Boolean, Text, JSON
from sqlalchemy.orm import relationship
from database import db
from datetime import datetime
import enum

class TipoInvestimento(enum.Enum):
    ACAO = "ACAO"
    FII = "FII"
    RENDA_FIXA = "RENDA_FIXA"
    CRIPTO = "CRIPTO"
    TESOURO = "TESOURO"

class TipoReceita(enum.Enum):
    UNICA = "unica"
    MENSAL = "mensal"

class TipoDespesa(enum.Enum):
    FIXA = "fixa"
    VARIAVEL = "variavel"
    INVESTIMENTO = "investimento"

class TipoUsuario(enum.Enum):
    SOCIO = "socio"
    CONTADOR = "contador"
    ADMIN = "admin"

class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    senha_hash = Column(String(200), nullable=False)
    role = Column(String(20), default="socio")  # socio, contador, admin
    cpf = Column(String(14), nullable=True)
    telefone = Column(String(20), nullable=True)
    mercadopago_token = Column(String(500), nullable=True)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    receitas = relationship("Receita", back_populates="usuario")
    despesas = relationship("Despesa", back_populates="usuario")
    investimentos = relationship("Investimento", back_populates="usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "role": self.role,
            "cpf": self.cpf,
            "telefone": self.telefone,
            "ativo": self.ativo,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    def is_contador(self):
        return self.role == "contador"

    def is_admin(self):
        return self.role == "admin"

    def is_socio(self):
        return self.role == "socio"

class StatusCliente(enum.Enum):
    ANALISE = "analise"
    APROVADO = "aprovado"
    REJEITADO = "rejeitado"
    CANCELADO = "cancelado"

class Cliente(db.Model):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True)
    nome = Column(String(200), nullable=False)
    email = Column(String(100), nullable=True)
    telefone = Column(String(20), nullable=True)
    cnpj_cpf = Column(String(20), nullable=True)
    valor_implementacao = Column(Float, default=0)
    valor_mensalidade = Column(Float, default=0)
    dia_vencimento = Column(Integer, default=10)  # Dia do mes para cobranca

    # Status do cliente
    status = Column(String(20), default="analise")  # analise, aprovado, rejeitado, cancelado

    # Pagamento da implementacao
    implementacao_paga = Column(Boolean, default=False)
    valor_pago_implementacao = Column(Float, default=0)
    data_pagamento_implementacao = Column(DateTime, nullable=True)
    pix_identificador = Column(String(100), nullable=True)  # Identificador do PIX para auto-aprovar
    mercadopago_id_implementacao = Column(String(100), nullable=True)

    # Datas
    data_aprovacao = Column(DateTime, nullable=True)
    data_inicio = Column(DateTime, nullable=True)  # Quando comeca a cobrar mensalidade

    ativo = Column(Boolean, default=True)
    is_meta = Column(Boolean, default=False)
    observacoes = Column(Text, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cobrancas = relationship("Cobranca", back_populates="cliente")

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "telefone": self.telefone,
            "cnpj_cpf": self.cnpj_cpf,
            "valor_implementacao": self.valor_implementacao,
            "valor_mensalidade": self.valor_mensalidade,
            "dia_vencimento": self.dia_vencimento,
            "status": self.status,
            "implementacao_paga": self.implementacao_paga,
            "valor_pago_implementacao": self.valor_pago_implementacao,
            "data_pagamento_implementacao": self.data_pagamento_implementacao.isoformat() if self.data_pagamento_implementacao else None,
            "pix_identificador": self.pix_identificador,
            "data_aprovacao": self.data_aprovacao.isoformat() if self.data_aprovacao else None,
            "data_inicio": self.data_inicio.isoformat() if self.data_inicio else None,
            "ativo": self.ativo,
            "is_meta": self.is_meta,
            "observacoes": self.observacoes,
            "usuario_id": self.usuario_id,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Cobranca(db.Model):
    """Cobranças mensais dos clientes"""
    __tablename__ = "cobrancas"

    id = Column(Integer, primary_key=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    descricao = Column(String(200), nullable=False)
    valor = Column(Float, nullable=False)
    mes_referencia = Column(Integer, nullable=False)  # 1-12
    ano_referencia = Column(Integer, nullable=False)
    data_vencimento = Column(DateTime, nullable=False)

    # Status da cobranca
    status = Column(String(20), default="pendente")  # pendente, pago, vencido, cancelado
    data_pagamento = Column(DateTime, nullable=True)
    valor_pago = Column(Float, default=0)
    mercadopago_id = Column(String(100), nullable=True)

    # Link de pagamento (se gerado)
    link_pagamento = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cliente = relationship("Cliente", back_populates="cobrancas")
    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "cliente_nome": self.cliente.nome if self.cliente else None,
            "descricao": self.descricao,
            "valor": self.valor,
            "mes_referencia": self.mes_referencia,
            "ano_referencia": self.ano_referencia,
            "data_vencimento": self.data_vencimento.isoformat() if self.data_vencimento else None,
            "status": self.status,
            "data_pagamento": self.data_pagamento.isoformat() if self.data_pagamento else None,
            "valor_pago": self.valor_pago,
            "link_pagamento": self.link_pagamento,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class Receita(db.Model):
    __tablename__ = "receitas"

    id = Column(Integer, primary_key=True)
    descricao = Column(String(200), nullable=False)
    valor_bruto = Column(Float, nullable=False)
    imposto = Column(Float, default=0.05)
    tipo = Column(String(20), default="mensal")
    data_inicio = Column(DateTime, nullable=False)
    meses = Column(Integer, nullable=True)
    ativo = Column(Boolean, default=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="receitas")

    def to_dict(self):
        return {
            "id": self.id,
            "descricao": self.descricao,
            "valor_bruto": self.valor_bruto,
            "imposto": self.imposto,
            "tipo": self.tipo,
            "data_inicio": self.data_inicio.isoformat() if self.data_inicio else None,
            "meses": self.meses,
            "ativo": self.ativo,
            "usuario_id": self.usuario_id
        }

class Despesa(db.Model):
    __tablename__ = "despesas"

    id = Column(Integer, primary_key=True)
    categoria = Column(String(50), nullable=False)
    descricao = Column(String(200), nullable=False)
    valor = Column(Float, nullable=False)
    tipo = Column(String(20), default="variavel")
    data = Column(DateTime, default=datetime.utcnow)
    origem = Column(String(50), default="manual")
    mercadopago_id = Column(String(100), nullable=True)
    ativo = Column(Boolean, default=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="despesas")

    def to_dict(self):
        return {
            "id": self.id,
            "categoria": self.categoria,
            "descricao": self.descricao,
            "valor": self.valor,
            "tipo": self.tipo,
            "data": self.data.isoformat() if self.data else None,
            "origem": self.origem,
            "mercadopago_id": self.mercadopago_id,
            "ativo": self.ativo,
            "usuario_id": self.usuario_id
        }

class Investimento(db.Model):
    __tablename__ = "investimentos"

    id = Column(Integer, primary_key=True)
    tipo = Column(String(20), nullable=False)
    ticker = Column(String(20), nullable=False)
    nome = Column(String(100), nullable=False)
    valor_investido = Column(Float, nullable=False)
    quantidade_cotas = Column(Float, nullable=False)
    preco_medio = Column(Float, nullable=False)
    preco_atual = Column(Float, nullable=False)
    dividendos_recebidos = Column(Float, default=0)
    dividendo_yield = Column(Float, default=0)
    data_compra = Column(DateTime, nullable=False)
    recomendacao_ia = Column(String(20), nullable=True)
    analise_ia = Column(Text, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="investimentos")

    def to_dict(self):
        valor_atual = self.quantidade_cotas * self.preco_atual
        lucro = valor_atual - self.valor_investido
        roi = (lucro / self.valor_investido * 100) if self.valor_investido > 0 else 0

        return {
            "id": self.id,
            "tipo": self.tipo,
            "ticker": self.ticker,
            "nome": self.nome,
            "valor_investido": self.valor_investido,
            "quantidade_cotas": self.quantidade_cotas,
            "preco_medio": self.preco_medio,
            "preco_atual": self.preco_atual,
            "valor_atual": valor_atual,
            "lucro": lucro,
            "roi": round(roi, 2),
            "dividendos_recebidos": self.dividendos_recebidos,
            "dividendo_yield": self.dividendo_yield,
            "data_compra": self.data_compra.isoformat() if self.data_compra else None,
            "recomendacao_ia": self.recomendacao_ia,
            "analise_ia": self.analise_ia,
            "usuario_id": self.usuario_id
        }

class CotacaoHistorico(db.Model):
    __tablename__ = "cotacoes_historico"

    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=False)
    preco = Column(Float, nullable=False)
    data = Column(DateTime, nullable=False)
    volume = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "ticker": self.ticker,
            "preco": self.preco,
            "data": self.data.isoformat() if self.data else None,
            "volume": self.volume
        }


class PushSubscription(db.Model):
    __tablename__ = "push_subscriptions"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    endpoint = Column(Text, nullable=False)
    p256dh_key = Column(String(200), nullable=False)
    auth_key = Column(String(100), nullable=False)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "endpoint": self.endpoint,
            "ativo": self.ativo,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class DocumentoFiscal(db.Model):
    """Notas fiscais, recibos e comprovantes para o contador"""
    __tablename__ = "documentos_fiscais"

    id = Column(Integer, primary_key=True)
    tipo = Column(String(50), nullable=False)  # nota_fiscal, recibo, comprovante, guia_imposto
    numero = Column(String(50), nullable=True)
    descricao = Column(String(300), nullable=False)
    valor = Column(Float, nullable=False)
    data_emissao = Column(DateTime, nullable=False)
    data_vencimento = Column(DateTime, nullable=True)
    status = Column(String(20), default="pendente")  # pendente, pago, vencido, cancelado
    arquivo_url = Column(String(500), nullable=True)
    arquivo_nome = Column(String(200), nullable=True)
    categoria = Column(String(50), nullable=True)
    fornecedor = Column(String(200), nullable=True)
    cnpj_fornecedor = Column(String(20), nullable=True)
    observacoes = Column(Text, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    despesa_id = Column(Integer, ForeignKey("despesas.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")
    despesa = relationship("Despesa")

    def to_dict(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "numero": self.numero,
            "descricao": self.descricao,
            "valor": self.valor,
            "data_emissao": self.data_emissao.isoformat() if self.data_emissao else None,
            "data_vencimento": self.data_vencimento.isoformat() if self.data_vencimento else None,
            "status": self.status,
            "arquivo_url": self.arquivo_url,
            "arquivo_nome": self.arquivo_nome,
            "categoria": self.categoria,
            "fornecedor": self.fornecedor,
            "cnpj_fornecedor": self.cnpj_fornecedor,
            "observacoes": self.observacoes,
            "usuario_id": self.usuario_id
        }


class RecomendacaoInvestimento(db.Model):
    """Recomendacoes de investimento geradas pela IA"""
    __tablename__ = "recomendacoes_investimento"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    ticker = Column(String(20), nullable=False)
    nome = Column(String(100), nullable=False)
    tipo = Column(String(20), nullable=False)  # ACAO, FII, RENDA_FIXA, CRIPTO, TESOURO
    valor_sugerido = Column(Float, nullable=False)
    percentual_carteira = Column(Float, nullable=False)
    rendimento_esperado = Column(Float, nullable=True)
    risco = Column(String(20), nullable=False)  # baixo, moderado, alto
    justificativa = Column(Text, nullable=False)
    fonte_noticia = Column(String(500), nullable=True)
    link_fonte = Column(String(500), nullable=True)
    data_noticia = Column(DateTime, nullable=True)
    status = Column(String(20), default="pendente")  # pendente, aceita, recusada
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "ticker": self.ticker,
            "nome": self.nome,
            "tipo": self.tipo,
            "valor_sugerido": self.valor_sugerido,
            "percentual_carteira": self.percentual_carteira,
            "rendimento_esperado": self.rendimento_esperado,
            "risco": self.risco,
            "justificativa": self.justificativa,
            "fonte_noticia": self.fonte_noticia,
            "link_fonte": self.link_fonte,
            "data_noticia": self.data_noticia.isoformat() if self.data_noticia else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class ConfiguracaoInvestimento(db.Model):
    """Configuracoes de investimento automatico"""
    __tablename__ = "configuracoes_investimento"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    percentual_separar = Column(Float, default=10.0)  # % do saldo positivo para investir
    perfil_risco = Column(String(20), default="moderado")  # conservador, moderado, arrojado
    investir_automatico = Column(Boolean, default=False)
    valor_minimo_investir = Column(Float, default=100.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "percentual_separar": self.percentual_separar,
            "perfil_risco": self.perfil_risco,
            "investir_automatico": self.investir_automatico,
            "valor_minimo_investir": self.valor_minimo_investir
        }


class CategoriaFrase(enum.Enum):
    ABERTURA = "abertura"           # Frases de impacto inicial
    PATRIMONIO = "patrimonio"       # Frases sobre o saldo/patrimônio
    META = "meta"                   # Frases sobre metas (milhão)
    FECHAMENTO = "fechamento"       # Frases de encerramento motivacional
    HOOK = "hook"                   # Ganchos virais para início de vídeo


class FraseViral(db.Model):
    """Frases virais para áudio motivacional baseadas em tendências"""
    __tablename__ = "frases_virais"

    id = Column(Integer, primary_key=True)
    texto = Column(Text, nullable=False)
    categoria = Column(String(30), nullable=False)  # abertura, patrimonio, meta, fechamento, hook
    fonte = Column(String(200), nullable=True)  # De onde veio a inspiração
    tendencia = Column(String(100), nullable=True)  # Tendência viral relacionada
    views_estimadas = Column(Integer, default=0)  # Views estimadas da tendência original
    score_viral = Column(Float, default=0)  # Score de viralização (0-100)

    # Controle de uso
    vezes_usado = Column(Integer, default=0)
    ultima_vez_usado = Column(DateTime, nullable=True)
    mes_ativo = Column(Integer, nullable=True)  # Mês em que está ativo (1-12)
    ano_ativo = Column(Integer, nullable=True)  # Ano em que está ativo

    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "texto": self.texto,
            "categoria": self.categoria,
            "fonte": self.fonte,
            "tendencia": self.tendencia,
            "views_estimadas": self.views_estimadas,
            "score_viral": self.score_viral,
            "vezes_usado": self.vezes_usado,
            "ultima_vez_usado": self.ultima_vez_usado.isoformat() if self.ultima_vez_usado else None,
            "mes_ativo": self.mes_ativo,
            "ano_ativo": self.ano_ativo,
            "ativo": self.ativo,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class AtualizacaoViralLog(db.Model):
    """Log de atualizações de frases virais"""
    __tablename__ = "atualizacao_viral_log"

    id = Column(Integer, primary_key=True)
    mes = Column(Integer, nullable=False)
    ano = Column(Integer, nullable=False)
    frases_geradas = Column(Integer, default=0)
    tendencias_analisadas = Column(Text, nullable=True)  # JSON com tendências
    fontes_consultadas = Column(Text, nullable=True)  # JSON com fontes
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "mes": self.mes,
            "ano": self.ano,
            "frases_geradas": self.frases_geradas,
            "tendencias_analisadas": self.tendencias_analisadas,
            "fontes_consultadas": self.fontes_consultadas,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TipoAudio(enum.Enum):
    BOAS_VINDAS = "boas_vindas"     # Audio para novos usuarios
    SALDO = "saldo"                  # Audio com saldo atual
    FALLBACK = "fallback"            # Audio de fallback quando saldo nao muda


class TipoAnomalia(enum.Enum):
    VALOR_INCOMUM = "valor_incomum"              # Valor fora do padrao para categoria
    NOVO_RECORRENTE = "novo_recorrente"          # Novo padrao de gasto recorrente detectado
    AUMENTO_GERAL = "aumento_geral"              # Aumento subito no gasto total
    DESCRICAO_INCOMUM = "descricao_incomum"      # Merchant/descricao incomum na categoria


class SeveridadeAnomalia(enum.Enum):
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"


class SpendingAnomaly(db.Model):
    """Anomalias detectadas nos gastos do usuario"""
    __tablename__ = "spending_anomalies"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    expense_id = Column(Integer, ForeignKey("despesas.id"), nullable=True)

    tipo = Column(String(30), nullable=False)  # TipoAnomalia value
    severidade = Column(String(10), nullable=False)  # SeveridadeAnomalia value
    descricao = Column(Text, nullable=False)  # Human-readable description from Claude

    valor_esperado = Column(Float, nullable=True)  # Expected value based on historical data
    valor_real = Column(Float, nullable=True)  # Actual value that triggered the anomaly

    categoria = Column(String(50), nullable=True)  # Category involved if applicable
    desvio_percentual = Column(Float, nullable=True)  # Percentage deviation from expected

    was_reviewed = Column(Boolean, default=False)
    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")
    despesa = relationship("Despesa")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "expense_id": self.expense_id,
            "tipo": self.tipo,
            "severidade": self.severidade,
            "descricao": self.descricao,
            "valor_esperado": self.valor_esperado,
            "valor_real": self.valor_real,
            "categoria": self.categoria,
            "desvio_percentual": self.desvio_percentual,
            "was_reviewed": self.was_reviewed,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "despesa": self.despesa.to_dict() if self.despesa else None
        }


class AudioCache(db.Model):
    """Cache de audios gerados para evitar re-geracao"""
    __tablename__ = "audio_cache"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)  # Null para audios gerais
    tipo = Column(String(30), nullable=False)  # boas_vindas, saldo, fallback
    texto_gerado = Column(Text, nullable=False)  # Texto que foi convertido em audio
    saldo_referencia = Column(Float, nullable=True)  # Saldo usado para gerar o audio
    audio_data = Column(Text, nullable=False)  # Audio em base64
    duracao_segundos = Column(Float, nullable=True)
    hash_conteudo = Column(String(64), nullable=True)  # Hash do texto para comparacao
    vezes_reproduzido = Column(Integer, default=0)
    ultima_reproducao = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)  # Quando o cache expira

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "tipo": self.tipo,
            "texto_gerado": self.texto_gerado,
            "saldo_referencia": self.saldo_referencia,
            "duracao_segundos": self.duracao_segundos,
            "vezes_reproduzido": self.vezes_reproduzido,
            "ultima_reproducao": self.ultima_reproducao.isoformat() if self.ultima_reproducao else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None
        }


class TipoAlerta(enum.Enum):
    ALTA = "alta"                    # Subida significativa (>5%)
    QUEDA = "queda"                  # Queda significativa (>5%)
    OPORTUNIDADE = "oportunidade"    # Oportunidade de compra/venda
    RISCO = "risco"                  # Alerta de risco identificado
    TENDENCIA = "tendencia"          # Mudanca de tendencia
    BENCHMARK = "benchmark"          # Comparacao com benchmark


class MarketAlert(db.Model):
    """Alertas de mercado gerados pelo agente de inteligencia"""
    __tablename__ = "market_alerts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    investimento_id = Column(Integer, ForeignKey("investimentos.id"), nullable=True)
    tipo = Column(String(30), nullable=False)  # alta, queda, oportunidade, risco, tendencia, benchmark
    ticker = Column(String(20), nullable=True)
    titulo = Column(String(200), nullable=False)
    mensagem = Column(Text, nullable=False)
    variacao_percentual = Column(Float, nullable=True)
    preco_atual = Column(Float, nullable=True)
    preco_anterior = Column(Float, nullable=True)
    recomendacao_ia = Column(Text, nullable=True)
    dados_adicionais = Column(Text, nullable=True)  # JSON com dados extras
    prioridade = Column(Integer, default=1)  # 1=baixa, 2=media, 3=alta
    was_read = Column(Boolean, default=False)
    was_notified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")
    investimento = relationship("Investimento")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "investimento_id": self.investimento_id,
            "tipo": self.tipo,
            "ticker": self.ticker,
            "titulo": self.titulo,
            "mensagem": self.mensagem,
            "variacao_percentual": self.variacao_percentual,
            "preco_atual": self.preco_atual,
            "preco_anterior": self.preco_anterior,
            "recomendacao_ia": self.recomendacao_ia,
            "dados_adicionais": self.dados_adicionais,
            "prioridade": self.prioridade,
            "was_read": self.was_read,
            "was_notified": self.was_notified,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class MonitoringStatus(db.Model):
    """Status de monitoramento por usuario"""
    __tablename__ = "monitoring_status"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, unique=True)
    is_active = Column(Boolean, default=False)
    interval_minutes = Column(Integer, default=30)
    last_check = Column(DateTime, nullable=True)
    next_check = Column(DateTime, nullable=True)
    alerts_generated = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "is_active": self.is_active,
            "interval_minutes": self.interval_minutes,
            "last_check": self.last_check.isoformat() if self.last_check else None,
            "next_check": self.next_check.isoformat() if self.next_check else None,
            "alerts_generated": self.alerts_generated,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class ConfiguracaoUsuario(db.Model):
    """Configuracoes personalizadas do usuario"""
    __tablename__ = "configuracoes_usuario"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, unique=True)

    # Meta financeira
    meta_valor = Column(Float, default=1000000.0)  # Meta padrao: 1 milhao
    meta_descricao = Column(String(100), default="Primeiro milhao")
    meta_prazo = Column(DateTime, nullable=True)  # Data limite para alcancar

    # Ultimo saldo conhecido (para sistema de fallback)
    ultimo_saldo = Column(Float, nullable=True)
    ultima_atualizacao_saldo = Column(DateTime, nullable=True)

    # Preferencias de audio
    audio_habilitado = Column(Boolean, default=True)
    voz_preferida = Column(String(50), default="Rachel")  # Voz do ElevenLabs
    velocidade_audio = Column(Float, default=1.0)

    # Controle de acesso
    primeiro_acesso = Column(Boolean, default=True)
    total_acessos = Column(Integer, default=0)
    ultimo_acesso = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "meta_valor": self.meta_valor,
            "meta_descricao": self.meta_descricao,
            "meta_prazo": self.meta_prazo.isoformat() if self.meta_prazo else None,
            "ultimo_saldo": self.ultimo_saldo,
            "ultima_atualizacao_saldo": self.ultima_atualizacao_saldo.isoformat() if self.ultima_atualizacao_saldo else None,
            "audio_habilitado": self.audio_habilitado,
            "voz_preferida": self.voz_preferida,
            "velocidade_audio": self.velocidade_audio,
            "primeiro_acesso": self.primeiro_acesso,
            "total_acessos": self.total_acessos,
            "ultimo_acesso": self.ultimo_acesso.isoformat() if self.ultimo_acesso else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TipoRecomendacao(enum.Enum):
    INVESTIMENTO = "investimento"
    DESPESA = "despesa"
    META = "meta"
    GERAL = "geral"


class AIRecommendation(db.Model):
    """Recomendacoes de IA com tracking para feedback loop"""
    __tablename__ = "ai_recommendations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    tipo = Column(String(30), nullable=False)  # investimento, despesa, meta, geral
    conteudo = Column(JSON, nullable=False)  # Conteudo estruturado da recomendacao
    modelo_usado = Column(String(100), nullable=False)  # Ex: claude-sonnet-4-20250514
    prompt_usado = Column(Text, nullable=True)  # Prompt que gerou a recomendacao
    contexto = Column(JSON, nullable=True)  # Dados de contexto usados
    confianca = Column(Float, nullable=True)  # Score de confianca (0-1)
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")
    feedbacks = relationship("RecommendationFeedback", back_populates="recommendation")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "tipo": self.tipo,
            "conteudo": self.conteudo,
            "modelo_usado": self.modelo_usado,
            "confianca": self.confianca,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "feedbacks": [f.to_dict() for f in self.feedbacks] if self.feedbacks else []
        }


class RecommendationFeedback(db.Model):
    """Feedback do usuario sobre recomendacoes de IA"""
    __tablename__ = "recommendation_feedbacks"

    id = Column(Integer, primary_key=True)
    recommendation_id = Column(Integer, ForeignKey("ai_recommendations.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    seguiu_recomendacao = Column(Boolean, nullable=False)  # Usuario seguiu a recomendacao?
    resultado_real = Column(Float, nullable=True)  # Resultado obtido (ex: ROI real)
    resultado_previsto = Column(Float, nullable=True)  # Resultado que foi previsto
    utilidade = Column(Integer, nullable=True)  # Rating de 1-5
    comentario = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    recommendation = relationship("AIRecommendation", back_populates="feedbacks")
    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "recommendation_id": self.recommendation_id,
            "user_id": self.user_id,
            "seguiu_recomendacao": self.seguiu_recomendacao,
            "resultado_real": self.resultado_real,
            "resultado_previsto": self.resultado_previsto,
            "utilidade": self.utilidade,
            "comentario": self.comentario,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class RecommendationAccuracy(db.Model):
    """Metricas de acuracia das recomendacoes por tipo e periodo"""
    __tablename__ = "recommendation_accuracy"

    id = Column(Integer, primary_key=True)
    tipo = Column(String(30), nullable=False)  # investimento, despesa, meta, geral
    total_recomendacoes = Column(Integer, default=0)
    acertos = Column(Integer, default=0)  # Recomendacoes que tiveram resultado positivo
    taxa_acerto = Column(Float, default=0.0)  # Percentual de acerto
    erro_medio = Column(Float, nullable=True)  # Erro medio entre previsto e real
    desvio_padrao = Column(Float, nullable=True)  # Desvio padrao do erro
    periodo = Column(String(20), nullable=False)  # Ex: "2024-01", "2024-Q1", "2024"
    modelo = Column(String(100), nullable=True)  # Modelo especifico
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "total_recomendacoes": self.total_recomendacoes,
            "acertos": self.acertos,
            "taxa_acerto": self.taxa_acerto,
            "erro_medio": self.erro_medio,
            "desvio_padrao": self.desvio_padrao,
            "periodo": self.periodo,
            "modelo": self.modelo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class ChatConversation(db.Model):
    """Conversas do chatbot financeiro"""
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    title = Column(String(200), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")

    def to_dict(self, include_messages=False):
        result = {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": len(self.messages) if self.messages else 0
        }
        if include_messages:
            result["messages"] = [msg.to_dict() for msg in self.messages]
        return result


class ChatMessage(db.Model):
    """Mensagens individuais das conversas"""
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' ou 'assistant'
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("ChatConversation", back_populates="messages")

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "tokens_used": self.tokens_used,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class FinancialHealthSnapshot(db.Model):
    """Snapshot da saude financeira do usuario - calculado periodicamente"""
    __tablename__ = "financial_health_snapshots"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    # Score geral (0-100)
    score = Column(Float, nullable=False)

    # Componentes do score (JSON com detalhes de cada componente)
    # Estrutura: {"taxa_poupanca": {"score": 80, "valor": 0.25, "peso": 20}, ...}
    componentes = Column(JSON, nullable=False)

    # Recomendacoes personalizadas geradas pela IA (JSON)
    # Estrutura: [{"titulo": "...", "descricao": "...", "prioridade": "alta", "categoria": "..."}]
    recomendacoes = Column(JSON, nullable=True)

    # Pontos fortes identificados (JSON)
    # Estrutura: [{"titulo": "...", "descricao": "...", "impacto": "..."}]
    pontos_fortes = Column(JSON, nullable=True)

    # Pontos fracos identificados (JSON)
    # Estrutura: [{"titulo": "...", "descricao": "...", "impacto": "...", "sugestao": "..."}]
    pontos_fracos = Column(JSON, nullable=True)

    # Proximos passos acionaveis (JSON)
    # Estrutura: [{"acao": "...", "prazo": "...", "impacto_esperado": "..."}]
    proximos_passos = Column(JSON, nullable=True)

    # Tendencia baseada em snapshots anteriores
    tendencia = Column(String(20), default="estavel")  # melhorando, piorando, estavel
    variacao_score = Column(Float, default=0)  # Diferenca em relacao ao snapshot anterior

    # Dados usados para o calculo (para auditoria)
    dados_calculo = Column(JSON, nullable=True)

    # Comparacao com metas
    meta_comparacao = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "score": self.score,
            "componentes": self.componentes,
            "recomendacoes": self.recomendacoes,
            "pontos_fortes": self.pontos_fortes,
            "pontos_fracos": self.pontos_fracos,
            "proximos_passos": self.proximos_passos,
            "tendencia": self.tendencia,
            "variacao_score": self.variacao_score,
            "dados_calculo": self.dados_calculo,
            "meta_comparacao": self.meta_comparacao,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    def to_summary(self):
        """Retorna um resumo simplificado para listagens"""
        return {
            "id": self.id,
            "score": self.score,
            "tendencia": self.tendencia,
            "variacao_score": self.variacao_score,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TipoCenarioEnum(enum.Enum):
    """Types of financial scenarios for simulation"""
    AUMENTAR_INVESTIMENTOS = "aumentar_investimentos"
    PERDER_EMPREGO = "perder_emprego"
    SELIC_MUDANCA = "selic_mudanca"
    COMPRAR_IMOVEL = "comprar_imovel"
    TER_FILHO = "ter_filho"
    ATINGIR_META = "atingir_meta"
    APOSENTADORIA = "aposentadoria"
    CUSTOM = "custom"


class ScenarioSimulation(db.Model):
    """Financial scenario simulations performed by users"""
    __tablename__ = "scenario_simulations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    pergunta = Column(Text, nullable=False)  # Original question from user
    tipo_cenario = Column(String(50), nullable=False)  # Type of scenario
    parametros = Column(Text, nullable=True)  # JSON with scenario parameters
    resultado = Column(Text, nullable=True)  # JSON with simulation result
    projecao_meses = Column(Integer, default=60)  # Projection period in months

    # Score impact
    score_antes = Column(Float, nullable=True)
    score_depois = Column(Float, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        import json as json_module
        return {
            "id": self.id,
            "user_id": self.user_id,
            "pergunta": self.pergunta,
            "tipo_cenario": self.tipo_cenario,
            "parametros": json_module.loads(self.parametros) if self.parametros else {},
            "resultado": json_module.loads(self.resultado) if self.resultado else {},
            "projecao_meses": self.projecao_meses,
            "score_antes": self.score_antes,
            "score_depois": self.score_depois,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    def to_summary(self):
        """Returns a summary without full result for listing"""
        import json as json_module
        resultado = json_module.loads(self.resultado) if self.resultado else {}
        return {
            "id": self.id,
            "pergunta": self.pergunta,
            "tipo_cenario": self.tipo_cenario,
            "projecao_meses": self.projecao_meses,
            "score_antes": self.score_antes,
            "score_depois": self.score_depois,
            "variacao_score": (self.score_depois - self.score_antes) if self.score_antes and self.score_depois else None,
            "viavel": resultado.get("viabilidade", {}).get("possivel", None),
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class CashflowPrediction(db.Model):
    """Previsoes de fluxo de caixa geradas pela IA"""
    __tablename__ = "cashflow_predictions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    mes_referencia = Column(Integer, nullable=False)  # 1-12
    ano_referencia = Column(Integer, nullable=False)
    receita_prevista = Column(Float, nullable=False)
    despesa_prevista = Column(Float, nullable=False)
    saldo_previsto = Column(Float, nullable=False)
    confianca = Column(Float, nullable=False)  # Nivel de confianca (0-100)
    detalhes = Column(Text, nullable=True)  # JSON com detalhes da previsao
    created_at = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")

    def to_dict(self):
        import json
        detalhes_json = None
        if self.detalhes:
            try:
                detalhes_json = json.loads(self.detalhes)
            except (json.JSONDecodeError, TypeError):
                detalhes_json = self.detalhes

        return {
            "id": self.id,
            "user_id": self.user_id,
            "mes_referencia": self.mes_referencia,
            "ano_referencia": self.ano_referencia,
            "receita_prevista": self.receita_prevista,
            "despesa_prevista": self.despesa_prevista,
            "saldo_previsto": self.saldo_previsto,
            "confianca": self.confianca,
            "detalhes": detalhes_json,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class CategoriaConhecimento(enum.Enum):
    """Categories for financial knowledge documents"""
    IMPOSTO_RENDA = "imposto_renda"
    INVESTIMENTOS = "investimentos"
    IOF = "iof"
    ISENCOES = "isencoes"
    PLANEJAMENTO = "planejamento"
    RENDA_FIXA = "renda_fixa"
    RENDA_VARIAVEL = "renda_variavel"
    FIIS = "fiis"
    TESOURO_DIRETO = "tesouro_direto"
    PREVIDENCIA = "previdencia"
    MERCADO_BRASILEIRO = "mercado_brasileiro"


class KnowledgeDocument(db.Model):
    """
    Documentos de conhecimento financeiro para RAG (Retrieval-Augmented Generation).
    Sincronizado com ChromaDB para busca semantica.
    """
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True)
    content = Column(Text, nullable=False)
    categoria = Column(String(50), nullable=False)
    fonte = Column(String(200), nullable=True)
    embedding_id = Column(String(64), nullable=True, unique=True)  # Hash ID no ChromaDB
    is_active = Column(Boolean, default=True)
    vezes_consultado = Column(Integer, default=0)
    ultima_consulta = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "content": self.content,
            "categoria": self.categoria,
            "fonte": self.fonte,
            "embedding_id": self.embedding_id,
            "is_active": self.is_active,
            "vezes_consultado": self.vezes_consultado,
            "ultima_consulta": self.ultima_consulta.isoformat() if self.ultima_consulta else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    def to_summary(self):
        """Returns a summary for listings"""
        return {
            "id": self.id,
            "content_preview": self.content[:200] + "..." if len(self.content) > 200 else self.content,
            "categoria": self.categoria,
            "fonte": self.fonte,
            "vezes_consultado": self.vezes_consultado,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
