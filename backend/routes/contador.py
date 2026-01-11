from flask import request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from . import contador_bp
from models import Usuario, Despesa, Receita, DocumentoFiscal, Cliente, Investimento
from database import db
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import io
import csv

def contador_required(f):
    """Decorator para verificar se usuario e contador ou admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = int(get_jwt_identity())
        usuario = Usuario.query.get(user_id)
        if not usuario or usuario.role not in ['contador', 'admin']:
            return jsonify({"error": "Acesso negado. Apenas contadores podem acessar este recurso."}), 403
        return f(*args, **kwargs)
    return decorated_function


@contador_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@contador_required
def dashboard_contador():
    """Dashboard completo para o contador"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    mes = request.args.get('mes', datetime.now().month, type=int)

    # Totais gerais
    total_receitas = db.session.query(func.sum(Receita.valor_bruto)).filter(
        extract('year', Receita.data_inicio) == ano
    ).scalar() or 0

    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    # Despesas por categoria
    despesas_categoria = db.session.query(
        Despesa.categoria,
        func.sum(Despesa.valor).label('total')
    ).filter(
        extract('year', Despesa.data) == ano
    ).group_by(Despesa.categoria).all()

    # Documentos pendentes
    docs_pendentes = DocumentoFiscal.query.filter_by(status='pendente').count()

    # Usuarios/Socios
    socios = Usuario.query.filter_by(role='socio', ativo=True).all()

    # Fluxo mensal
    fluxo_mensal = []
    for m in range(1, 13):
        receita_mes = db.session.query(func.sum(Receita.valor_bruto)).filter(
            extract('year', Receita.data_inicio) == ano,
            extract('month', Receita.data_inicio) == m
        ).scalar() or 0

        despesa_mes = db.session.query(func.sum(Despesa.valor)).filter(
            extract('year', Despesa.data) == ano,
            extract('month', Despesa.data) == m
        ).scalar() or 0

        fluxo_mensal.append({
            "mes": m,
            "receita": receita_mes,
            "despesa": despesa_mes,
            "saldo": receita_mes - despesa_mes
        })

    return jsonify({
        "resumo": {
            "total_receitas": total_receitas,
            "total_despesas": total_despesas,
            "lucro_bruto": total_receitas - total_despesas,
            "docs_pendentes": docs_pendentes,
            "total_socios": len(socios)
        },
        "despesas_por_categoria": [{"categoria": c, "total": t} for c, t in despesas_categoria],
        "fluxo_mensal": fluxo_mensal,
        "socios": [s.to_dict() for s in socios]
    })


@contador_bp.route('/documentos', methods=['GET'])
@jwt_required()
@contador_required
def listar_documentos():
    """Lista todos os documentos fiscais"""
    tipo = request.args.get('tipo')
    status = request.args.get('status')
    ano = request.args.get('ano', type=int)
    mes = request.args.get('mes', type=int)

    query = DocumentoFiscal.query

    if tipo:
        query = query.filter_by(tipo=tipo)
    if status:
        query = query.filter_by(status=status)
    if ano:
        query = query.filter(extract('year', DocumentoFiscal.data_emissao) == ano)
    if mes:
        query = query.filter(extract('month', DocumentoFiscal.data_emissao) == mes)

    documentos = query.order_by(DocumentoFiscal.data_emissao.desc()).all()

    return jsonify([d.to_dict() for d in documentos])


@contador_bp.route('/documentos', methods=['POST'])
@jwt_required()
@contador_required
def criar_documento():
    """Cria novo documento fiscal"""
    data = request.get_json()

    documento = DocumentoFiscal(
        tipo=data.get('tipo'),
        numero=data.get('numero'),
        descricao=data.get('descricao'),
        valor=data.get('valor'),
        data_emissao=datetime.fromisoformat(data.get('data_emissao')),
        data_vencimento=datetime.fromisoformat(data.get('data_vencimento')) if data.get('data_vencimento') else None,
        status=data.get('status', 'pendente'),
        categoria=data.get('categoria'),
        fornecedor=data.get('fornecedor'),
        cnpj_fornecedor=data.get('cnpj_fornecedor'),
        observacoes=data.get('observacoes'),
        usuario_id=get_jwt_identity()
    )

    db.session.add(documento)
    db.session.commit()

    return jsonify(documento.to_dict()), 201


@contador_bp.route('/documentos/<int:id>', methods=['PUT'])
@jwt_required()
@contador_required
def atualizar_documento(id):
    """Atualiza documento fiscal"""
    documento = DocumentoFiscal.query.get_or_404(id)
    data = request.get_json()

    for campo in ['tipo', 'numero', 'descricao', 'valor', 'status', 'categoria', 'fornecedor', 'cnpj_fornecedor', 'observacoes']:
        if campo in data:
            setattr(documento, campo, data[campo])

    if 'data_emissao' in data:
        documento.data_emissao = datetime.fromisoformat(data['data_emissao'])
    if 'data_vencimento' in data:
        documento.data_vencimento = datetime.fromisoformat(data['data_vencimento']) if data['data_vencimento'] else None

    db.session.commit()

    return jsonify(documento.to_dict())


@contador_bp.route('/relatorio/dre', methods=['GET'])
@jwt_required()
@contador_required
def relatorio_dre():
    """Gera DRE - Demonstracao do Resultado do Exercicio"""
    ano = request.args.get('ano', datetime.now().year, type=int)

    # Receita Bruta
    receita_bruta = db.session.query(func.sum(Receita.valor_bruto)).filter(
        extract('year', Receita.data_inicio) == ano
    ).scalar() or 0

    # Impostos sobre vendas (estimado 5%)
    impostos_vendas = receita_bruta * 0.05

    # Receita Liquida
    receita_liquida = receita_bruta - impostos_vendas

    # Despesas por categoria
    despesas = db.session.query(
        Despesa.categoria,
        func.sum(Despesa.valor).label('total')
    ).filter(
        extract('year', Despesa.data) == ano
    ).group_by(Despesa.categoria).all()

    despesas_dict = {c: float(t) for c, t in despesas}
    total_despesas = sum(despesas_dict.values())

    # Lucro Operacional
    lucro_operacional = receita_liquida - total_despesas

    # IRPJ e CSLL (estimado 15%)
    impostos_lucro = max(0, lucro_operacional * 0.15)

    # Lucro Liquido
    lucro_liquido = lucro_operacional - impostos_lucro

    return jsonify({
        "periodo": ano,
        "receita_bruta": receita_bruta,
        "impostos_sobre_vendas": impostos_vendas,
        "receita_liquida": receita_liquida,
        "despesas": despesas_dict,
        "total_despesas": total_despesas,
        "lucro_operacional": lucro_operacional,
        "impostos_sobre_lucro": impostos_lucro,
        "lucro_liquido": lucro_liquido
    })


@contador_bp.route('/relatorio/balanco', methods=['GET'])
@jwt_required()
@contador_required
def relatorio_balanco():
    """Gera Balanco Patrimonial simplificado"""
    ano = request.args.get('ano', datetime.now().year, type=int)

    # Ativos
    total_receitas = db.session.query(func.sum(Receita.valor_bruto)).filter(
        extract('year', Receita.data_inicio) <= ano
    ).scalar() or 0

    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        extract('year', Despesa.data) <= ano
    ).scalar() or 0

    # Investimentos
    total_investimentos = db.session.query(func.sum(Investimento.valor_investido)).scalar() or 0

    # Caixa estimado
    caixa = total_receitas - total_despesas - total_investimentos

    return jsonify({
        "periodo": ano,
        "ativo": {
            "circulante": {
                "caixa": max(0, caixa),
                "total": max(0, caixa)
            },
            "nao_circulante": {
                "investimentos": total_investimentos,
                "total": total_investimentos
            },
            "total": max(0, caixa) + total_investimentos
        },
        "passivo": {
            "circulante": {
                "contas_a_pagar": 0,
                "total": 0
            },
            "patrimonio_liquido": {
                "capital_social": 0,
                "lucros_acumulados": total_receitas - total_despesas,
                "total": total_receitas - total_despesas
            },
            "total": total_receitas - total_despesas
        }
    })


@contador_bp.route('/exportar/csv', methods=['GET'])
@jwt_required()
@contador_required
def exportar_csv():
    """Exporta dados para CSV"""
    tipo = request.args.get('tipo', 'despesas')  # despesas, receitas, documentos
    ano = request.args.get('ano', datetime.now().year, type=int)
    mes = request.args.get('mes', type=int)

    output = io.StringIO()
    writer = csv.writer(output)

    if tipo == 'despesas':
        query = Despesa.query.filter(extract('year', Despesa.data) == ano)
        if mes:
            query = query.filter(extract('month', Despesa.data) == mes)
        items = query.all()

        writer.writerow(['ID', 'Data', 'Descricao', 'Categoria', 'Valor', 'Tipo', 'Origem'])
        for d in items:
            writer.writerow([d.id, d.data.strftime('%Y-%m-%d'), d.descricao, d.categoria, d.valor, d.tipo, d.origem])

    elif tipo == 'receitas':
        query = Receita.query.filter(extract('year', Receita.data_inicio) == ano)
        if mes:
            query = query.filter(extract('month', Receita.data_inicio) == mes)
        items = query.all()

        writer.writerow(['ID', 'Data', 'Descricao', 'Valor Bruto', 'Imposto', 'Tipo'])
        for r in items:
            writer.writerow([r.id, r.data_inicio.strftime('%Y-%m-%d'), r.descricao, r.valor_bruto, r.imposto, r.tipo])

    elif tipo == 'documentos':
        query = DocumentoFiscal.query.filter(extract('year', DocumentoFiscal.data_emissao) == ano)
        if mes:
            query = query.filter(extract('month', DocumentoFiscal.data_emissao) == mes)
        items = query.all()

        writer.writerow(['ID', 'Tipo', 'Numero', 'Data Emissao', 'Descricao', 'Valor', 'Status', 'Fornecedor', 'CNPJ'])
        for doc in items:
            writer.writerow([doc.id, doc.tipo, doc.numero, doc.data_emissao.strftime('%Y-%m-%d'),
                           doc.descricao, doc.valor, doc.status, doc.fornecedor, doc.cnpj_fornecedor])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{tipo}_{ano}_{mes or "anual"}.csv'
    )


@contador_bp.route('/usuarios', methods=['GET'])
@jwt_required()
@contador_required
def listar_usuarios():
    """Lista todos os usuarios (socios)"""
    usuarios = Usuario.query.filter(Usuario.role != 'contador').all()
    return jsonify([u.to_dict() for u in usuarios])


@contador_bp.route('/usuarios/<int:id>/movimentacao', methods=['GET'])
@jwt_required()
@contador_required
def movimentacao_usuario(id):
    """Retorna movimentacao financeira de um usuario"""
    ano = request.args.get('ano', datetime.now().year, type=int)

    usuario = Usuario.query.get_or_404(id)

    receitas = Receita.query.filter_by(usuario_id=id).filter(
        extract('year', Receita.data_inicio) == ano
    ).all()

    despesas = Despesa.query.filter_by(usuario_id=id).filter(
        extract('year', Despesa.data) == ano
    ).all()

    return jsonify({
        "usuario": usuario.to_dict(),
        "receitas": [r.to_dict() for r in receitas],
        "despesas": [d.to_dict() for d in despesas],
        "total_receitas": sum(r.valor_bruto for r in receitas),
        "total_despesas": sum(d.valor for d in despesas)
    })


@contador_bp.route('/obrigacoes', methods=['GET'])
@jwt_required()
@contador_required
def obrigacoes_fiscais():
    """Lista obrigacoes fiscais e prazos"""
    ano = datetime.now().year
    mes = datetime.now().month

    obrigacoes = [
        {
            "nome": "DAS - Simples Nacional",
            "descricao": "Documento de Arrecadacao do Simples Nacional",
            "periodicidade": "Mensal",
            "prazo": f"20/{mes:02d}/{ano}",
            "status": "pendente"
        },
        {
            "nome": "GFIP/SEFIP",
            "descricao": "Guia de Recolhimento do FGTS e Informacoes a Previdencia",
            "periodicidade": "Mensal",
            "prazo": f"07/{mes:02d}/{ano}",
            "status": "pendente"
        },
        {
            "nome": "EFD-Reinf",
            "descricao": "Escrituracao Fiscal Digital de Retencoes",
            "periodicidade": "Mensal",
            "prazo": f"15/{mes:02d}/{ano}",
            "status": "pendente"
        },
        {
            "nome": "DCTFWeb",
            "descricao": "Declaracao de Debitos e Creditos Tributarios Federais Web",
            "periodicidade": "Mensal",
            "prazo": f"15/{mes:02d}/{ano}",
            "status": "pendente"
        },
        {
            "nome": "DEFIS",
            "descricao": "Declaracao de Informacoes Socioeconomicas e Fiscais",
            "periodicidade": "Anual",
            "prazo": f"31/03/{ano}",
            "status": "pendente" if mes <= 3 else "entregue"
        },
        {
            "nome": "ECD",
            "descricao": "Escrituracao Contabil Digital",
            "periodicidade": "Anual",
            "prazo": f"30/06/{ano}",
            "status": "pendente" if mes <= 6 else "entregue"
        },
        {
            "nome": "ECF",
            "descricao": "Escrituracao Contabil Fiscal",
            "periodicidade": "Anual",
            "prazo": f"31/07/{ano}",
            "status": "pendente" if mes <= 7 else "entregue"
        }
    ]

    return jsonify(obrigacoes)
