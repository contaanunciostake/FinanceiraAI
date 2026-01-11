from flask import request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from . import audio_bp
from services import ElevenLabsService, MercadoPagoMonitor
from models import Receita, Despesa, Cliente, Usuario, ConfiguracaoUsuario, AudioCache
from database import db
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import hashlib
import base64


def _get_audio_mimetype(audio_bytes: bytes) -> str:
    """Detecta o mimetype do audio baseado nos magic bytes"""
    if audio_bytes[:4] == b'RIFF':
        return 'audio/wav'
    elif audio_bytes[:3] == b'ID3' or audio_bytes[:2] == b'\xff\xfb' or audio_bytes[:2] == b'\xff\xfa':
        return 'audio/mpeg'
    else:
        # Default para mpeg
        return 'audio/mpeg'


def _audio_response(audio_bytes: bytes, filename: str = 'audio') -> Response:
    """Cria Response com mimetype correto baseado no formato do audio"""
    mimetype = _get_audio_mimetype(audio_bytes)
    ext = 'wav' if mimetype == 'audio/wav' else 'mp3'
    return Response(
        audio_bytes,
        mimetype=mimetype,
        headers={'Content-Disposition': f'inline; filename={filename}.{ext}'}
    )

@audio_bp.route('/saldo', methods=['GET'])
@jwt_required()
def audio_saldo():
    """
    Gera audio completo do relatorio financeiro do usuario incluindo:
    - Saldo liquido atual (25% do socio)
    - Mensalidades recorrentes
    - Implementacoes
    - Meta de 1 milhao e quanto falta
    - Estimativa de tempo para atingir a meta
    """
    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    mes = datetime.now().month
    ano = datetime.now().year

    # Receitas do mes (considerando receitas recorrentes ativas)
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()

    receita_bruta_mes = 0
    for r in receitas:
        data_inicio = r.data_inicio
        meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

        if r.tipo == 'unica':
            if data_inicio.month == mes and data_inicio.year == ano:
                receita_bruta_mes += r.valor_bruto
        else:  # mensal
            if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                receita_bruta_mes += r.valor_bruto

    # Despesas do mes
    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    # Clientes ativos - mensalidades e implementacoes
    clientes = Cliente.query.filter_by(usuario_id=user_id, ativo=True, is_meta=False).all()
    total_mensalidades = sum(c.valor_mensalidade or 0 for c in clientes)
    total_implementacoes = sum(c.valor_implementacao or 0 for c in clientes)
    clientes_ativos = len(clientes)

    # Saldo Mercado Pago
    mp_service = MercadoPagoMonitor()
    saldo_mp = mp_service.obter_saldo()

    # Calcular saldo liquido
    # Receita bruta - impostos (5%) = receita liquida empresa
    # Receita liquida empresa - reserva empresa (20%) = disponivel para socios
    # Cada socio recebe sua parte (40% cada = 80% total, ou 25% se considerar individual)

    receita_liquida_empresa = receita_bruta_mes * 0.95  # 5% imposto
    reserva_empresa = receita_liquida_empresa * 0.20    # 20% reserva
    disponivel_socios = receita_liquida_empresa - reserva_empresa
    parte_socio = disponivel_socios * 0.50  # 50% para cada socio (40/80 = 50%)

    # Saldo do socio = parte do lucro - suas despesas + saldo MP
    saldo_interno = parte_socio - total_despesas
    saldo_total = saldo_interno + saldo_mp.get('disponivel', 0)

    # Calcular saldo liquido acumulado (historico)
    # Para meta de 1 milhao, precisamos do acumulado total
    receitas_total = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas_total = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True
    ).scalar() or 0

    receita_bruta_total = 0
    for r in receitas_total:
        # Calcular meses ativos da receita
        if r.tipo == 'unica':
            receita_bruta_total += r.valor_bruto
        else:
            data_inicio = r.data_inicio
            hoje = datetime.now()
            meses_ativos = (hoje.year - data_inicio.year) * 12 + (hoje.month - data_inicio.month) + 1
            if r.meses:
                meses_ativos = min(meses_ativos, r.meses)
            receita_bruta_total += r.valor_bruto * meses_ativos

    # Saldo liquido acumulado do socio
    receita_liquida_total = receita_bruta_total * 0.95 * 0.80 * 0.50  # impostos, reserva, parte socio
    saldo_liquido_acumulado = receita_liquida_total - despesas_total + saldo_mp.get('disponivel', 0)

    # Gerar audio completo
    elevenlabs = ElevenLabsService()
    dados = {
        'nome_usuario': usuario.nome.split()[0],  # Primeiro nome
        'saldo_liquido': max(0, saldo_liquido_acumulado),
        'total_mensalidades': total_mensalidades,
        'total_implementacoes': total_implementacoes,
        'receita_bruta_mes': receita_bruta_mes,
        'despesas_mes': total_despesas,
        'clientes_ativos': clientes_ativos,
        'meta': 1000000,
        'percentual_socio': 0.25  # 25% aproximado considerando impostos e reserva
    }

    audio_bytes = elevenlabs.gerar_relatorio_audio(dados)

    if audio_bytes:
        return _audio_response(audio_bytes, 'relatorio')
    else:
        return jsonify({"error": "Erro ao gerar audio. Verifique a API Key do ElevenLabs."}), 500


@audio_bp.route('/relatorio', methods=['GET'])
@jwt_required()
def audio_relatorio_completo():
    """Alias para /saldo - retorna o relatorio completo em audio"""
    return audio_saldo()


@audio_bp.route('/saldo/texto', methods=['GET'])
@jwt_required()
def texto_saldo():
    """Retorna os dados do relatorio em formato JSON (para debug/frontend)"""
    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    mes = datetime.now().month
    ano = datetime.now().year

    # Receitas do mes
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()

    receita_bruta_mes = 0
    for r in receitas:
        data_inicio = r.data_inicio
        meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

        if r.tipo == 'unica':
            if data_inicio.month == mes and data_inicio.year == ano:
                receita_bruta_mes += r.valor_bruto
        else:
            if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                receita_bruta_mes += r.valor_bruto

    # Despesas do mes
    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    # Clientes
    clientes = Cliente.query.filter_by(usuario_id=user_id, ativo=True, is_meta=False).all()
    total_mensalidades = sum(c.valor_mensalidade or 0 for c in clientes)
    total_implementacoes = sum(c.valor_implementacao or 0 for c in clientes)

    # Mercado Pago
    mp_service = MercadoPagoMonitor()
    saldo_mp = mp_service.obter_saldo()

    # Calcular saldo liquido acumulado
    despesas_total = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True
    ).scalar() or 0

    receita_bruta_total = 0
    for r in receitas:
        if r.tipo == 'unica':
            receita_bruta_total += r.valor_bruto
        else:
            data_inicio = r.data_inicio
            hoje = datetime.now()
            meses_ativos = (hoje.year - data_inicio.year) * 12 + (hoje.month - data_inicio.month) + 1
            if r.meses:
                meses_ativos = min(meses_ativos, r.meses)
            receita_bruta_total += r.valor_bruto * meses_ativos

    receita_liquida_total = receita_bruta_total * 0.95 * 0.80 * 0.50
    saldo_liquido = receita_liquida_total - despesas_total + saldo_mp.get('disponivel', 0)

    # Meta de 1 milhao
    meta = 1000000
    falta_meta = max(0, meta - saldo_liquido)
    progresso = min(100, (saldo_liquido / meta) * 100) if meta > 0 else 0

    # Tempo estimado
    receita_socio_mes = (receita_bruta_mes * 0.95 * 0.80 * 0.50) - total_despesas
    if receita_socio_mes > 0:
        meses_restantes = falta_meta / receita_socio_mes
        anos_estimados = int(meses_restantes // 12)
        meses_estimados = int(meses_restantes % 12)
    else:
        anos_estimados = 0
        meses_estimados = 0

    elevenlabs = ElevenLabsService()

    return jsonify({
        "usuario": usuario.nome,
        "mes_referencia": f"{mes}/{ano}",
        "receita_bruta_mes": receita_bruta_mes,
        "despesas_mes": total_despesas,
        "saldo_liquido_acumulado": saldo_liquido,
        "saldo_liquido_extenso": elevenlabs.numero_por_extenso(max(0, saldo_liquido)),
        "clientes": {
            "ativos": len(clientes),
            "mensalidades": total_mensalidades,
            "implementacoes": total_implementacoes
        },
        "mercado_pago": saldo_mp,
        "meta_milhao": {
            "meta": meta,
            "atual": saldo_liquido,
            "falta": falta_meta,
            "falta_extenso": elevenlabs.numero_por_extenso(falta_meta),
            "progresso_percentual": round(progresso, 2),
            "tempo_estimado": {
                "anos": anos_estimados,
                "meses": meses_estimados
            }
        }
    })


@audio_bp.route('/falar', methods=['POST'])
@jwt_required()
def falar_texto():
    """Gera audio de qualquer texto personalizado"""
    data = request.get_json()
    texto = data.get('texto', '')

    if not texto:
        return jsonify({"error": "Texto e obrigatorio"}), 400

    elevenlabs = ElevenLabsService()
    audio_bytes = elevenlabs.gerar_audio_texto(texto)

    if audio_bytes:
        return _audio_response(audio_bytes, 'audio')
    else:
        return jsonify({"error": "Erro ao gerar audio"}), 500


@audio_bp.route('/boas-vindas', methods=['GET'])
def audio_boas_vindas():
    """Gera audio de boas vindas (nao requer autenticacao)"""
    elevenlabs = ElevenLabsService()
    audio_bytes = elevenlabs.gerar_audio_boas_vindas()

    if audio_bytes:
        return _audio_response(audio_bytes, 'boas-vindas')
    else:
        return jsonify({"error": "Erro ao gerar audio. Verifique a API Key do ElevenLabs."}), 500


@audio_bp.route('/boas-vindas/<nome>', methods=['GET'])
def audio_boas_vindas_nome(nome):
    """Gera audio de boas vindas personalizado com nome"""
    elevenlabs = ElevenLabsService()
    audio_bytes = elevenlabs.gerar_audio_boas_vindas(nome)

    if audio_bytes:
        return _audio_response(audio_bytes, 'boas-vindas')
    else:
        return jsonify({"error": "Erro ao gerar audio. Verifique a API Key do ElevenLabs."}), 500


# ==================== SISTEMA INTELIGENTE DE AUDIO ====================

def _obter_ou_criar_config(user_id):
    """Obtem ou cria configuracao do usuario"""
    config = ConfiguracaoUsuario.query.filter_by(usuario_id=user_id).first()
    if not config:
        config = ConfiguracaoUsuario(usuario_id=user_id)
        db.session.add(config)
        db.session.commit()
    return config


def _calcular_saldo_usuario(user_id):
    """Calcula o saldo liquido acumulado do usuario"""
    mes = datetime.now().month
    ano = datetime.now().year

    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas_total = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True
    ).scalar() or 0

    receita_bruta_total = 0
    for r in receitas:
        if r.tipo == 'unica':
            receita_bruta_total += r.valor_bruto
        else:
            data_inicio = r.data_inicio
            hoje = datetime.now()
            meses_ativos = (hoje.year - data_inicio.year) * 12 + (hoje.month - data_inicio.month) + 1
            if r.meses:
                meses_ativos = min(meses_ativos, r.meses)
            receita_bruta_total += r.valor_bruto * meses_ativos

    mp_service = MercadoPagoMonitor()
    saldo_mp = mp_service.obter_saldo()

    receita_liquida_total = receita_bruta_total * 0.95 * 0.80 * 0.50
    saldo_liquido = receita_liquida_total - despesas_total + saldo_mp.get('disponivel', 0)

    return max(0, saldo_liquido)


@audio_bp.route('/smart', methods=['GET'])
def audio_smart():
    """
    Endpoint inteligente de audio que decide qual audio tocar:
    - Novo usuario sem saldo: audio de boas-vindas especial
    - Usuario com saldo inalterado: retorna ultimo audio em cache
    - Usuario com saldo alterado: gera novo audio personalizado

    Aceita token opcional - se nao tiver, trata como novo usuario
    """
    try:
        verify_jwt_in_request(optional=True)
        user_id = get_jwt_identity()
    except:
        user_id = None

    elevenlabs = ElevenLabsService()

    # Sem token = usuario nao logado = boas-vindas generica
    if not user_id:
        audio_bytes = elevenlabs.gerar_audio_boas_vindas()
        if audio_bytes:
            return _audio_response(audio_bytes, 'boas-vindas')
        return jsonify({"error": "Erro ao gerar audio"}), 500

    user_id = int(user_id)
    usuario = Usuario.query.get(user_id)
    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    # Obter/criar configuracao do usuario
    config = _obter_ou_criar_config(user_id)

    # Calcular saldo atual
    saldo_atual = _calcular_saldo_usuario(user_id)

    # Incrementar contador de acessos
    config.total_acessos = (config.total_acessos or 0) + 1
    config.ultimo_acesso = datetime.now()

    # CENARIO 1: Primeiro acesso do usuario
    if config.primeiro_acesso:
        config.primeiro_acesso = False
        config.ultimo_saldo = saldo_atual
        config.ultima_atualizacao_saldo = datetime.now()
        db.session.commit()

        # Audio especial de primeiro acesso
        texto_primeiro_acesso = f"""
        Oi {usuario.nome.split()[0]}! Seja muito bem-vindo ao FinanceiraAI!
        Eu vou ser sua assistente financeira pessoal.
        Estou aqui pra te ajudar a conquistar o seu primeiro milhao.
        Vamos juntos nessa jornada!
        Toda vez que voce abrir o app, vou te contar como esta seu patrimonio.
        Bora comecar?
        """
        audio_bytes = elevenlabs.gerar_audio_texto(texto_primeiro_acesso)

        if audio_bytes:
            # Cachear o audio
            audio_cache = AudioCache(
                usuario_id=user_id,
                tipo='boas_vindas',
                texto_gerado=texto_primeiro_acesso,
                saldo_referencia=saldo_atual,
                audio_data=base64.b64encode(audio_bytes).decode('utf-8'),
                hash_conteudo=hashlib.sha256(texto_primeiro_acesso.encode()).hexdigest(),
                vezes_reproduzido=1,
                ultima_reproducao=datetime.now()
            )
            db.session.add(audio_cache)
            db.session.commit()

            return _audio_response(audio_bytes, 'boas-vindas')

    # CENARIO 2: Saldo nao mudou - usar audio em cache ou fallback
    saldo_anterior = config.ultimo_saldo or 0
    diferenca = abs(saldo_atual - saldo_anterior)

    # Considerar "inalterado" se diferenca for menor que R$ 10
    if diferenca < 10:
        # Buscar ultimo audio em cache
        ultimo_cache = AudioCache.query.filter_by(
            usuario_id=user_id
        ).order_by(AudioCache.created_at.desc()).first()

        if ultimo_cache and ultimo_cache.audio_data:
            # Incrementar contador
            ultimo_cache.vezes_reproduzido = (ultimo_cache.vezes_reproduzido or 0) + 1
            ultimo_cache.ultima_reproducao = datetime.now()
            db.session.commit()

            audio_bytes = base64.b64decode(ultimo_cache.audio_data)
            return _audio_response(audio_bytes, 'relatorio')
        else:
            # Fallback: gerar frase do dia
            audio_bytes = elevenlabs.gerar_audio_boas_vindas(usuario.nome.split()[0])
            if audio_bytes:
                return _audio_response(audio_bytes, 'fallback')

    # CENARIO 3: Saldo mudou - gerar novo audio personalizado
    config.ultimo_saldo = saldo_atual
    config.ultima_atualizacao_saldo = datetime.now()
    db.session.commit()

    # Buscar dados completos para o relatorio
    clientes = Cliente.query.filter_by(usuario_id=user_id, ativo=True, is_meta=False).all()
    total_mensalidades = sum(c.valor_mensalidade or 0 for c in clientes)
    total_implementacoes = sum(c.valor_implementacao or 0 for c in clientes)

    mes = datetime.now().month
    ano = datetime.now().year
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    receita_bruta_mes = 0
    for r in receitas:
        data_inicio = r.data_inicio
        meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)
        if r.tipo == 'unica':
            if data_inicio.month == mes and data_inicio.year == ano:
                receita_bruta_mes += r.valor_bruto
        else:
            if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                receita_bruta_mes += r.valor_bruto

    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    dados = {
        'nome_usuario': usuario.nome.split()[0],
        'saldo_liquido': saldo_atual,
        'total_mensalidades': total_mensalidades,
        'total_implementacoes': total_implementacoes,
        'receita_bruta_mes': receita_bruta_mes,
        'despesas_mes': total_despesas,
        'clientes_ativos': len(clientes),
        'meta': config.meta_valor or 1000000,
        'percentual_socio': 0.25
    }

    audio_bytes = elevenlabs.gerar_relatorio_audio(dados)

    if audio_bytes:
        # Cachear novo audio
        audio_cache = AudioCache(
            usuario_id=user_id,
            tipo='saldo',
            texto_gerado=f"Relatorio de saldo: R$ {saldo_atual:.2f}",
            saldo_referencia=saldo_atual,
            audio_data=base64.b64encode(audio_bytes).decode('utf-8'),
            vezes_reproduzido=1,
            ultima_reproducao=datetime.now()
        )
        db.session.add(audio_cache)
        db.session.commit()

        return _audio_response(audio_bytes, 'relatorio')

    # Fallback final
    audio_bytes = elevenlabs.gerar_audio_boas_vindas(usuario.nome.split()[0])
    if audio_bytes:
        return _audio_response(audio_bytes, 'fallback')

    return jsonify({"error": "Erro ao gerar audio"}), 500


# ==================== CONFIGURACAO DE META ====================

@audio_bp.route('/config', methods=['GET'])
@jwt_required()
def obter_config():
    """Retorna as configuracoes do usuario"""
    user_id = int(get_jwt_identity())
    config = _obter_ou_criar_config(user_id)
    return jsonify(config.to_dict())


@audio_bp.route('/config', methods=['PUT'])
@jwt_required()
def atualizar_config():
    """Atualiza as configuracoes do usuario"""
    user_id = int(get_jwt_identity())
    config = _obter_ou_criar_config(user_id)
    data = request.get_json()

    # Atualizar meta
    if 'meta_valor' in data:
        config.meta_valor = float(data['meta_valor'])
    if 'meta_descricao' in data:
        config.meta_descricao = data['meta_descricao']
    if 'meta_prazo' in data:
        if data['meta_prazo']:
            config.meta_prazo = datetime.fromisoformat(data['meta_prazo'].replace('Z', '+00:00'))
        else:
            config.meta_prazo = None

    # Preferencias de audio
    if 'audio_habilitado' in data:
        config.audio_habilitado = bool(data['audio_habilitado'])
    if 'voz_preferida' in data:
        config.voz_preferida = data['voz_preferida']
    if 'velocidade_audio' in data:
        config.velocidade_audio = float(data['velocidade_audio'])

    db.session.commit()
    return jsonify(config.to_dict())


@audio_bp.route('/config/meta', methods=['PUT'])
@jwt_required()
def atualizar_meta():
    """Endpoint simplificado para atualizar apenas a meta"""
    user_id = int(get_jwt_identity())
    config = _obter_ou_criar_config(user_id)
    data = request.get_json()

    if 'valor' in data:
        config.meta_valor = float(data['valor'])
    if 'descricao' in data:
        config.meta_descricao = data['descricao']

    db.session.commit()

    return jsonify({
        "success": True,
        "meta_valor": config.meta_valor,
        "meta_descricao": config.meta_descricao
    })


@audio_bp.route('/cache/limpar', methods=['DELETE'])
@jwt_required()
def limpar_cache_audio():
    """Limpa o cache de audio do usuario (forca geracao de novo audio)"""
    user_id = int(get_jwt_identity())

    AudioCache.query.filter_by(usuario_id=user_id).delete()
    db.session.commit()

    return jsonify({"success": True, "message": "Cache de audio limpo"})


@audio_bp.route('/cache/stats', methods=['GET'])
@jwt_required()
def stats_cache_audio():
    """Retorna estatisticas do cache de audio do usuario"""
    user_id = int(get_jwt_identity())

    audios = AudioCache.query.filter_by(usuario_id=user_id).all()

    total_audios = len(audios)
    total_reproducoes = sum(a.vezes_reproduzido or 0 for a in audios)

    return jsonify({
        "total_audios_em_cache": total_audios,
        "total_reproducoes": total_reproducoes,
        "audios": [a.to_dict() for a in audios]
    })


# ==================== FRASES VIRAIS ====================

@audio_bp.route('/viral/frases', methods=['GET'])
@jwt_required()
def listar_frases_virais():
    """Lista todas as frases virais disponíveis"""
    from services import ViralPhrasesService

    categoria = request.args.get('categoria')
    apenas_ativas = request.args.get('ativas', 'true').lower() == 'true'

    viral_service = ViralPhrasesService()
    frases = viral_service.listar_frases(db.session, categoria, apenas_ativas)

    return jsonify(frases)


@audio_bp.route('/viral/atualizar', methods=['POST'])
@jwt_required()
def atualizar_frases_virais():
    """
    Atualiza banco de frases virais com novas tendências
    Deve ser chamado 1x por mês
    """
    from services import ViralPhrasesService

    viral_service = ViralPhrasesService()
    resultado = viral_service.atualizar_frases_virais(db.session)

    return jsonify(resultado)


@audio_bp.route('/viral/adicionar', methods=['POST'])
@jwt_required()
def adicionar_frase_viral():
    """Adiciona uma frase viral manualmente"""
    from services import ViralPhrasesService

    data = request.get_json()
    texto = data.get('texto')
    categoria = data.get('categoria')
    fonte = data.get('fonte')

    if not texto or not categoria:
        return jsonify({"error": "texto e categoria são obrigatórios"}), 400

    categorias_validas = ['abertura', 'patrimonio', 'meta', 'fechamento', 'hook']
    if categoria not in categorias_validas:
        return jsonify({"error": f"categoria deve ser uma de: {categorias_validas}"}), 400

    viral_service = ViralPhrasesService()
    frase = viral_service.adicionar_frase_manual(db.session, texto, categoria, fonte)

    return jsonify(frase), 201


@audio_bp.route('/viral/roteiro', methods=['GET'])
@jwt_required()
def gerar_roteiro_viral():
    """
    Gera um roteiro completo com frases virais para gravação
    Retorna as frases separadas por categoria + roteiro completo
    """
    from services import ViralPhrasesService

    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    # Buscar dados do usuário (mesma lógica do /saldo)
    mes = datetime.now().month
    ano = datetime.now().year

    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas_total = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True
    ).scalar() or 0

    receita_bruta_total = 0
    receita_bruta_mes = 0
    for r in receitas:
        data_inicio = r.data_inicio
        meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

        if r.tipo == 'unica':
            receita_bruta_total += r.valor_bruto
            if data_inicio.month == mes and data_inicio.year == ano:
                receita_bruta_mes += r.valor_bruto
        else:
            hoje = datetime.now()
            meses_ativos = (hoje.year - data_inicio.year) * 12 + (hoje.month - data_inicio.month) + 1
            if r.meses:
                meses_ativos = min(meses_ativos, r.meses)
            receita_bruta_total += r.valor_bruto * meses_ativos
            if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                receita_bruta_mes += r.valor_bruto

    mp_service = MercadoPagoMonitor()
    saldo_mp = mp_service.obter_saldo()

    receita_liquida_total = receita_bruta_total * 0.95 * 0.80 * 0.50
    saldo_liquido = receita_liquida_total - despesas_total + saldo_mp.get('disponivel', 0)

    # Calcular tempo estimado
    despesas_mes = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    receita_socio_mes = (receita_bruta_mes * 0.95 * 0.80 * 0.50) - despesas_mes
    meta = 1000000
    falta_meta = max(0, meta - saldo_liquido)

    if receita_socio_mes > 0 and falta_meta > 0:
        meses_restantes = falta_meta / receita_socio_mes
        anos = int(meses_restantes // 12)
        meses = int(meses_restantes % 12)
    else:
        anos = 0
        meses = 0

    dados = {
        'nome_usuario': usuario.nome.split()[0],
        'saldo_liquido': max(0, saldo_liquido),
        'meta': meta,
        'tempo_estimado_anos': anos,
        'tempo_estimado_meses': meses
    }

    viral_service = ViralPhrasesService()
    roteiro = viral_service.gerar_roteiro_completo(db.session, dados)

    return jsonify(roteiro)


@audio_bp.route('/viral/audio', methods=['GET'])
@jwt_required()
def gerar_audio_viral():
    """
    Gera áudio com frases virais do banco de dados
    Com efeitos de áudio profissionais aplicados
    """
    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    # Preset de áudio (opcional via query param)
    preset = request.args.get('preset', 'futurista')
    aplicar_efeitos = request.args.get('efeitos', 'true').lower() == 'true'

    # Buscar dados financeiros
    mes = datetime.now().month
    ano = datetime.now().year

    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas_total = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True
    ).scalar() or 0

    receita_bruta_total = 0
    receita_bruta_mes = 0
    for r in receitas:
        data_inicio = r.data_inicio
        meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

        if r.tipo == 'unica':
            receita_bruta_total += r.valor_bruto
            if data_inicio.month == mes and data_inicio.year == ano:
                receita_bruta_mes += r.valor_bruto
        else:
            hoje = datetime.now()
            meses_ativos = (hoje.year - data_inicio.year) * 12 + (hoje.month - data_inicio.month) + 1
            if r.meses:
                meses_ativos = min(meses_ativos, r.meses)
            receita_bruta_total += r.valor_bruto * meses_ativos
            if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                receita_bruta_mes += r.valor_bruto

    mp_service = MercadoPagoMonitor()
    saldo_mp = mp_service.obter_saldo()

    receita_liquida_total = receita_bruta_total * 0.95 * 0.80 * 0.50
    saldo_liquido = receita_liquida_total - despesas_total + saldo_mp.get('disponivel', 0)

    despesas_mes = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    dados = {
        'nome_usuario': usuario.nome.split()[0],
        'saldo_liquido': max(0, saldo_liquido),
        'receita_bruta_mes': receita_bruta_mes,
        'despesas_mes': despesas_mes,
        'meta': 1000000
    }

    elevenlabs = ElevenLabsService()
    elevenlabs.set_preset(preset)
    audio_bytes = elevenlabs.gerar_relatorio_audio_viral(db.session, dados, aplicar_efeitos)

    if audio_bytes:
        return _audio_response(audio_bytes, 'relatorio-viral')
    else:
        return jsonify({"error": "Erro ao gerar audio"}), 500


@audio_bp.route('/presets', methods=['GET'])
def listar_presets():
    """Lista os presets de áudio disponíveis"""
    return jsonify({
        "presets": [
            {
                "id": "profissional",
                "nome": "Profissional",
                "descricao": "Som limpo com reverb sutil. Ideal para apresentações."
            },
            {
                "id": "futurista",
                "nome": "Futurista",
                "descricao": "Flanger + delay. Som mais robótico/digital. Ideal para vídeos virais."
            },
            {
                "id": "misterioso",
                "nome": "Misterioso",
                "descricao": "Reverb longo + chorus. Som envolvente e misterioso."
            },
            {
                "id": "impactante",
                "nome": "Impactante",
                "descricao": "Compressão forte + presença. Som poderoso e direto."
            }
        ],
        "default": "futurista"
    })
