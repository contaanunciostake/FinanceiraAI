#!/usr/bin/env python3
"""
Teste completo de TODOS os endpoints do FinanceiraAI
"""
import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000/api"

# Cores para output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

def ok(msg):
    print(f"{GREEN}✓ {msg}{RESET}")

def fail(msg):
    print(f"{RED}✗ {msg}{RESET}")

def info(msg):
    print(f"{BLUE}→ {msg}{RESET}")

def section(msg):
    print(f"\n{YELLOW}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{RESET}\n")

results = {"passed": 0, "failed": 0, "errors": []}

def test(name, response, expected_status=200):
    global results
    try:
        if response.status_code == expected_status:
            ok(f"{name} - Status {response.status_code}")
            results["passed"] += 1
            return True
        else:
            fail(f"{name} - Esperado {expected_status}, recebeu {response.status_code}")
            try:
                print(f"   Response: {response.json()}")
            except:
                print(f"   Response: {response.text[:200]}")
            results["failed"] += 1
            results["errors"].append(name)
            return False
    except Exception as e:
        fail(f"{name} - Erro: {e}")
        results["failed"] += 1
        results["errors"].append(name)
        return False

# ==================== HEALTH CHECK ====================
section("HEALTH CHECK")
r = requests.get(f"{BASE_URL}/health")
test("Health Check", r)
print(f"   {r.json()}")

# ==================== AUTH ====================
section("AUTH - Autenticacao")

# Login Victor
info("Login como Victor...")
r = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "victor@financeiraai.com",
    "senha": "victor123"
})
test("Login Victor", r)
victor_token = r.json().get("access_token") if r.status_code == 200 else None
victor_headers = {"Authorization": f"Bearer {victor_token}"} if victor_token else {}

# Login Presley
info("Login como Presley...")
r = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "presley@financeiraai.com",
    "senha": "presley123"
})
test("Login Presley", r)
presley_token = r.json().get("access_token") if r.status_code == 200 else None
presley_headers = {"Authorization": f"Bearer {presley_token}"} if presley_token else {}

# Login Contador
info("Login como Contador...")
r = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "contador@financeiraai.com",
    "senha": "contador123"
})
test("Login Contador", r)
contador_token = r.json().get("access_token") if r.status_code == 200 else None
contador_headers = {"Authorization": f"Bearer {contador_token}"} if contador_token else {}

# Get Me
r = requests.get(f"{BASE_URL}/auth/me", headers=victor_headers)
test("GET /auth/me", r)

# ==================== RECEITAS ====================
section("RECEITAS - CRUD Completo")

# Criar receita para Victor
info("Criando receita para Victor...")
r = requests.post(f"{BASE_URL}/receitas", headers=victor_headers, json={
    "descricao": "Salario Victor",
    "valor_bruto": 15000.00,
    "imposto": 0.15,
    "tipo": "mensal",
    "data_inicio": datetime.now().isoformat()
})
test("POST /receitas (Victor)", r, 201)
receita_victor_id = r.json().get("id") if r.status_code == 201 else None

# Criar receita para Presley
info("Criando receita para Presley...")
r = requests.post(f"{BASE_URL}/receitas", headers=presley_headers, json={
    "descricao": "Salario Presley",
    "valor_bruto": 12000.00,
    "imposto": 0.10,
    "tipo": "mensal",
    "data_inicio": datetime.now().isoformat()
})
test("POST /receitas (Presley)", r, 201)

# Listar receitas Victor
r = requests.get(f"{BASE_URL}/receitas", headers=victor_headers)
test("GET /receitas (Victor)", r)
print(f"   Victor tem {len(r.json())} receita(s)")

# Listar receitas Presley
r = requests.get(f"{BASE_URL}/receitas", headers=presley_headers)
test("GET /receitas (Presley)", r)
print(f"   Presley tem {len(r.json())} receita(s)")

# Atualizar receita
if receita_victor_id:
    r = requests.put(f"{BASE_URL}/receitas/{receita_victor_id}", headers=victor_headers, json={
        "valor_bruto": 16000.00
    })
    test("PUT /receitas/:id", r)

# Resumo anual
r = requests.get(f"{BASE_URL}/receitas/resumo", headers=victor_headers, params={"ano": 2025})
test("GET /receitas/resumo", r)

# ==================== DESPESAS ====================
section("DESPESAS - CRUD Completo")

# Criar despesa Victor
info("Criando despesas para Victor...")
r = requests.post(f"{BASE_URL}/expenses", headers=victor_headers, json={
    "categoria": "Alimentacao",
    "descricao": "Almoco",
    "valor": 45.90,
    "tipo": "variavel",
    "data": datetime.now().isoformat()
})
test("POST /expenses (Victor)", r, 201)
despesa_victor_id = r.json().get("id") if r.status_code == 201 else None

# Criar despesa Presley
info("Criando despesas para Presley...")
r = requests.post(f"{BASE_URL}/expenses", headers=presley_headers, json={
    "categoria": "Transporte",
    "descricao": "Uber",
    "valor": 28.50,
    "tipo": "variavel",
    "data": datetime.now().isoformat()
})
test("POST /expenses (Presley)", r, 201)

# Listar despesas
r = requests.get(f"{BASE_URL}/expenses", headers=victor_headers)
test("GET /expenses (Victor)", r)
print(f"   Victor tem {len(r.json())} despesa(s)")

# Resumo mensal
r = requests.get(f"{BASE_URL}/expenses/resumo", headers=victor_headers)
test("GET /expenses/resumo", r)

# Atualizar despesa
if despesa_victor_id:
    r = requests.put(f"{BASE_URL}/expenses/{despesa_victor_id}", headers=victor_headers, json={
        "valor": 50.00
    })
    test("PUT /expenses/:id", r)

# ==================== CLIENTES ====================
section("CLIENTES - CRUD Completo")

# Criar cliente
info("Criando cliente para Victor...")
r = requests.post(f"{BASE_URL}/clientes", headers=victor_headers, json={
    "nome": "Cliente Teste ABC",
    "valor_implementacao": 5000.00,
    "valor_mensalidade": 500.00,
    "ativo": True,
    "is_meta": False
})
test("POST /clientes", r, 201)
cliente_id = r.json().get("id") if r.status_code == 201 else None

# Criar meta
info("Criando meta...")
r = requests.post(f"{BASE_URL}/clientes", headers=victor_headers, json={
    "nome": "Meta: Empresa XYZ",
    "valor_implementacao": 10000.00,
    "valor_mensalidade": 1000.00,
    "is_meta": True
})
test("POST /clientes (meta)", r, 201)
meta_id = r.json().get("id") if r.status_code == 201 else None

# Listar clientes
r = requests.get(f"{BASE_URL}/clientes", headers=victor_headers)
test("GET /clientes", r)

# Resumo
r = requests.get(f"{BASE_URL}/clientes/resumo", headers=victor_headers)
test("GET /clientes/resumo", r)

# Converter meta
if meta_id:
    r = requests.post(f"{BASE_URL}/clientes/converter-meta/{meta_id}", headers=victor_headers)
    test("POST /clientes/converter-meta/:id", r)

# ==================== INVESTIMENTOS ====================
section("INVESTIMENTOS - CRUD + Analises")

# Criar investimento
info("Criando investimento...")
r = requests.post(f"{BASE_URL}/investments", headers=victor_headers, json={
    "tipo": "ACAO",
    "ticker": "ITUB4",
    "nome": "Itau Unibanco",
    "valor_investido": 5000.00,
    "quantidade_cotas": 100,
    "preco_medio": 50.00,
    "data_compra": datetime.now().isoformat()
})
test("POST /investments", r, 201)
invest_id = r.json().get("id") if r.status_code == 201 else None

# Listar
r = requests.get(f"{BASE_URL}/investments", headers=victor_headers)
test("GET /investments", r)

# Cotacao
r = requests.get(f"{BASE_URL}/investments/cotacao/ITUB4", headers=victor_headers)
test("GET /investments/cotacao/:ticker", r)

# Historico
r = requests.get(f"{BASE_URL}/investments/historico/ITUB4", headers=victor_headers)
test("GET /investments/historico/:ticker", r)

# Analise carteira
r = requests.get(f"{BASE_URL}/investments/analise-carteira", headers=victor_headers)
test("GET /investments/analise-carteira", r)

# Atualizar cotacoes
r = requests.post(f"{BASE_URL}/investments/atualizar-cotacoes", headers=victor_headers)
test("POST /investments/atualizar-cotacoes", r)

# Analise IA
if invest_id:
    r = requests.get(f"{BASE_URL}/investments/analise-ia/{invest_id}", headers=victor_headers)
    test("GET /investments/analise-ia/:id", r)

# Sugestoes
r = requests.get(f"{BASE_URL}/investments/sugestoes", headers=victor_headers, params={
    "perfil": "moderado",
    "valor": 10000
})
test("GET /investments/sugestoes", r)

# Carteira ideal
r = requests.post(f"{BASE_URL}/investments/carteira-ideal", headers=victor_headers, json={
    "patrimonio": 100000,
    "objetivos": {"horizonte": "longo_prazo", "risco": "moderado"}
})
test("POST /investments/carteira-ideal", r)

# Configuracao de investimento
r = requests.get(f"{BASE_URL}/investments/configuracao", headers=victor_headers)
test("GET /investments/configuracao", r)

r = requests.put(f"{BASE_URL}/investments/configuracao", headers=victor_headers, json={
    "percentual_separar": 15.0,
    "perfil_risco": "moderado"
})
test("PUT /investments/configuracao", r)

# Saldo disponivel
r = requests.get(f"{BASE_URL}/investments/saldo-disponivel", headers=victor_headers)
test("GET /investments/saldo-disponivel", r)
print(f"   {r.json()}")

# Recomendacoes inteligentes
r = requests.get(f"{BASE_URL}/investments/recomendacoes-inteligentes", headers=victor_headers)
test("GET /investments/recomendacoes-inteligentes", r)

# Listar recomendacoes
r = requests.get(f"{BASE_URL}/investments/recomendacoes", headers=victor_headers)
test("GET /investments/recomendacoes", r)

# ==================== MERCADO PAGO ====================
section("MERCADO PAGO - Transacoes e Saldo")

# Transacoes
r = requests.get(f"{BASE_URL}/mercadopago/transacoes", headers=victor_headers)
test("GET /mercadopago/transacoes", r)
print(f"   Transacoes: {len(r.json())} encontradas")

# Saldo
r = requests.get(f"{BASE_URL}/mercadopago/saldo", headers=victor_headers)
test("GET /mercadopago/saldo", r)
print(f"   Saldo: {r.json()}")

# Sincronizar
r = requests.post(f"{BASE_URL}/mercadopago/sincronizar", headers=victor_headers)
test("POST /mercadopago/sincronizar", r)

# Categorizar
r = requests.post(f"{BASE_URL}/mercadopago/categorizar", headers=victor_headers, json={
    "descricao": "iFood almoco"
})
test("POST /mercadopago/categorizar", r)
print(f"   Categoria: {r.json()}")

# VAPID Key
r = requests.get(f"{BASE_URL}/mercadopago/push/vapid-key")
test("GET /mercadopago/push/vapid-key", r)

# ==================== CONTADOR ====================
section("CONTADOR - Dashboard e Relatorios")

# Dashboard (precisa ser contador)
r = requests.get(f"{BASE_URL}/contador/dashboard", headers=contador_headers)
test("GET /contador/dashboard", r)
if r.status_code == 200:
    data = r.json()
    print(f"   Total Receitas: R$ {data['resumo']['total_receitas']:.2f}")
    print(f"   Total Despesas: R$ {data['resumo']['total_despesas']:.2f}")
    print(f"   Lucro Bruto: R$ {data['resumo']['lucro_bruto']:.2f}")
    print(f"   Total Socios: {data['resumo']['total_socios']}")

# Documentos - Criar
r = requests.post(f"{BASE_URL}/contador/documentos", headers=contador_headers, json={
    "tipo": "nota_fiscal",
    "numero": "NF-001",
    "descricao": "Nota Fiscal de Servico",
    "valor": 5000.00,
    "data_emissao": datetime.now().isoformat(),
    "status": "pendente",
    "fornecedor": "Empresa ABC",
    "cnpj_fornecedor": "12.345.678/0001-00"
})
test("POST /contador/documentos", r, 201)

# Documentos - Listar
r = requests.get(f"{BASE_URL}/contador/documentos", headers=contador_headers)
test("GET /contador/documentos", r)

# Relatorio DRE
r = requests.get(f"{BASE_URL}/contador/relatorio/dre", headers=contador_headers, params={"ano": 2025})
test("GET /contador/relatorio/dre", r)
if r.status_code == 200:
    dre = r.json()
    print(f"   Receita Bruta: R$ {dre['receita_bruta']:.2f}")
    print(f"   Lucro Liquido: R$ {dre['lucro_liquido']:.2f}")

# Relatorio Balanco
r = requests.get(f"{BASE_URL}/contador/relatorio/balanco", headers=contador_headers)
test("GET /contador/relatorio/balanco", r)

# Usuarios
r = requests.get(f"{BASE_URL}/contador/usuarios", headers=contador_headers)
test("GET /contador/usuarios", r)
print(f"   Usuarios: {len(r.json())}")

# Obrigacoes fiscais
r = requests.get(f"{BASE_URL}/contador/obrigacoes", headers=contador_headers)
test("GET /contador/obrigacoes", r)
print(f"   Obrigacoes: {len(r.json())}")

# Exportar CSV
r = requests.get(f"{BASE_URL}/contador/exportar/csv", headers=contador_headers, params={
    "tipo": "despesas",
    "ano": 2025
})
test("GET /contador/exportar/csv", r)

# Acesso negado para socio
r = requests.get(f"{BASE_URL}/contador/dashboard", headers=victor_headers)
test("GET /contador/dashboard (socio - deve negar)", r, 403)

# ==================== AUDIO ====================
section("AUDIO - ElevenLabs")

# Texto do saldo
r = requests.get(f"{BASE_URL}/audio/saldo/texto", headers=victor_headers)
test("GET /audio/saldo/texto", r)
if r.status_code == 200:
    print(f"   Saldo: R$ {r.json()['saldo']:.2f}")
    print(f"   Extenso: {r.json()['saldo_extenso']}")

# Audio saldo (pode falhar se ElevenLabs nao tiver creditos)
r = requests.get(f"{BASE_URL}/audio/saldo", headers=victor_headers)
if r.status_code == 200 and r.headers.get('content-type') == 'audio/mpeg':
    ok("GET /audio/saldo - Audio gerado com sucesso")
    results["passed"] += 1
else:
    info("GET /audio/saldo - Audio nao gerado (verificar API ElevenLabs)")

# Boas vindas
r = requests.get(f"{BASE_URL}/audio/boas-vindas")
if r.status_code == 200:
    ok("GET /audio/boas-vindas")
    results["passed"] += 1
else:
    info("GET /audio/boas-vindas - Verificar API ElevenLabs")

# ==================== CLAUDE AI ====================
section("CLAUDE AI - Analises")

# Dica diaria
r = requests.get(f"{BASE_URL}/ai/dica-diaria", headers=victor_headers)
test("GET /ai/dica-diaria", r)
if r.status_code == 200:
    print(f"   Dica: {r.json().get('dica', r.json())[:100]}...")

# ==================== DELETAR DADOS DE TESTE ====================
section("CLEANUP - Deletando dados de teste")

# Deletar investimento
if invest_id:
    r = requests.delete(f"{BASE_URL}/investments/{invest_id}", headers=victor_headers)
    test("DELETE /investments/:id", r)

# Deletar despesa
if despesa_victor_id:
    r = requests.delete(f"{BASE_URL}/expenses/{despesa_victor_id}", headers=victor_headers)
    test("DELETE /expenses/:id", r)

# Deletar cliente
if cliente_id:
    r = requests.delete(f"{BASE_URL}/clientes/{cliente_id}", headers=victor_headers)
    test("DELETE /clientes/:id", r)

# ==================== RESULTADO FINAL ====================
section("RESULTADO FINAL")
total = results["passed"] + results["failed"]
print(f"Total de testes: {total}")
print(f"{GREEN}Passou: {results['passed']}{RESET}")
print(f"{RED}Falhou: {results['failed']}{RESET}")

if results["errors"]:
    print(f"\n{RED}Endpoints com erro:{RESET}")
    for e in results["errors"]:
        print(f"  - {e}")

if results["failed"] == 0:
    print(f"\n{GREEN}{'='*60}")
    print("  TODOS OS TESTES PASSARAM! Sistema 100% funcional!")
    print(f"{'='*60}{RESET}")
else:
    print(f"\n{YELLOW}{'='*60}")
    print(f"  {results['failed']} teste(s) falharam. Verificar endpoints acima.")
    print(f"{'='*60}{RESET}")
