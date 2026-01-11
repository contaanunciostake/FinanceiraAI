import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

class MercadoPagoMonitor:
    def __init__(self):
        self.access_token = os.getenv('MERCADOPAGO_ACCESS_TOKEN')
        self.sdk = None

        if self.access_token:
            try:
                import mercadopago
                self.sdk = mercadopago.SDK(self.access_token)
            except ImportError:
                print("Mercado Pago SDK nao instalado")

    def buscar_transacoes(self, dias: int = 30) -> List[Dict[str, Any]]:
        """Busca todas as transacoes dos ultimos X dias"""
        if not self.sdk:
            return self._transacoes_mock()

        try:
            filters = {
                "begin_date": (datetime.now() - timedelta(days=dias)).strftime("%Y-%m-%dT00:00:00.000-03:00"),
                "end_date": datetime.now().strftime("%Y-%m-%dT23:59:59.999-03:00"),
                "sort": "date_created",
                "criteria": "desc"
            }

            result = self.sdk.payment().search(filters)

            if result["status"] == 200:
                return self.processar_transacoes(result["response"]["results"])
            else:
                return []
        except Exception as e:
            print(f"Erro ao buscar transacoes: {e}")
            return self._transacoes_mock()

    def processar_transacoes(self, pagamentos: List[Dict]) -> List[Dict[str, Any]]:
        """Processa lista de pagamentos do Mercado Pago"""
        transacoes = []

        for p in pagamentos:
            transacao = {
                "id": str(p.get("id")),
                "descricao": p.get("description", "Sem descricao"),
                "valor": abs(float(p.get("transaction_amount", 0))),
                "data": p.get("date_created"),
                "status": p.get("status"),
                "tipo": "entrada" if p.get("transaction_amount", 0) > 0 else "saida",
                "categoria": self.categorizar_gasto(p.get("description", "")),
                "payer_email": p.get("payer", {}).get("email", ""),
                "payment_method": p.get("payment_method_id", "")
            }
            transacoes.append(transacao)

        return transacoes

    def categorizar_gasto(self, descricao: str) -> str:
        """Categoriza o gasto automaticamente baseado na descricao"""
        descricao_lower = descricao.lower() if descricao else ""

        categorias = {
            'Transporte': ['uber', 'gas', 'combustivel', '99', 'estacionamento', 'taxi', 'posto', 'gasolina'],
            'Alimentacao': ['ifood', 'restaurante', 'mercado', 'padaria', 'lanche', 'pizza', 'burger', 'cafe', 'rappi'],
            'Moradia': ['aluguel', 'condominio', 'luz', 'agua', 'internet', 'celular', 'telefone', 'energia', 'gas'],
            'Lazer': ['netflix', 'spotify', 'cinema', 'bar', 'show', 'teatro', 'amazon', 'disney', 'hbo', 'game'],
            'Saude': ['farmacia', 'medico', 'consulta', 'exame', 'hospital', 'clinica', 'drogaria', 'remedio'],
            'Educacao': ['curso', 'livro', 'escola', 'faculdade', 'udemy', 'alura', 'mensalidade'],
            'Compras': ['amazon', 'mercadolivre', 'magalu', 'americanas', 'shopee', 'aliexpress'],
            'Servicos': ['assinatura', 'mensalidade', 'servico', 'manutencao']
        }

        for categoria, palavras in categorias.items():
            for palavra in palavras:
                if palavra in descricao_lower:
                    return categoria

        return 'Outros'

    def sincronizar_despesas(self, db_session, usuario_id: int) -> Dict[str, Any]:
        """Sincroniza transacoes com banco de dados usando classificacao IA"""
        from models import Despesa
        from .expense_classifier import ExpenseClassifier

        transacoes = self.buscar_transacoes()
        novos = 0
        atualizados = 0

        # Initialize AI classifier
        classifier = ExpenseClassifier()

        # Get user's expense history for pattern detection
        historico = db_session.query(Despesa).filter_by(
            usuario_id=usuario_id,
            ativo=True
        ).order_by(Despesa.data.desc()).limit(50).all()

        historico_dicts = [d.to_dict() for d in historico]

        # Collect transactions to classify
        transacoes_para_classificar = []
        transacoes_indices = []

        for i, t in enumerate(transacoes):
            if t["tipo"] == "saida" and t["status"] == "approved":
                existente = db_session.query(Despesa).filter_by(
                    mercadopago_id=t["id"]
                ).first()

                if not existente:
                    transacoes_para_classificar.append({
                        "descricao": t["descricao"],
                        "valor": t["valor"],
                        "data": datetime.fromisoformat(t["data"].replace("Z", "+00:00")) if t["data"] else datetime.now(),
                        "origem": "mercadopago"
                    })
                    transacoes_indices.append(i)

        # Batch classify new transactions
        if transacoes_para_classificar:
            classificacoes = classifier.classify_batch(
                transacoes_para_classificar,
                historico_usuario=historico_dicts
            )

            # Create expenses with AI classification
            for idx, (trans_idx, classificacao) in enumerate(zip(transacoes_indices, classificacoes)):
                t = transacoes[trans_idx]
                trans_data = transacoes_para_classificar[idx]

                despesa = Despesa(
                    categoria=classificacao.categoria,
                    descricao=t["descricao"],
                    valor=t["valor"],
                    tipo=classificacao.tipo_sugerido,
                    data=trans_data["data"],
                    origem="mercadopago",
                    mercadopago_id=t["id"],
                    usuario_id=usuario_id
                )
                db_session.add(despesa)
                novos += 1

            db_session.commit()

        return {
            "total_processadas": len(transacoes),
            "novas_despesas": novos,
            "atualizadas": atualizados,
            "classificadas_por_ia": novos
        }

    def obter_saldo(self) -> Dict[str, Any]:
        """Obtem saldo atual da conta Mercado Pago"""
        if not self.sdk:
            return {"disponivel": 0, "pendente": 0, "total": 0}

        try:
            result = self.sdk.account().get()
            if result["status"] == 200:
                data = result["response"]
                return {
                    "disponivel": data.get("available_balance", 0),
                    "pendente": data.get("pending_balance", 0),
                    "total": data.get("total_balance", 0)
                }
        except Exception as e:
            print(f"Erro ao obter saldo: {e}")

        return {"disponivel": 0, "pendente": 0, "total": 0}

    def _transacoes_mock(self) -> List[Dict[str, Any]]:
        """Retorna transacoes mock para desenvolvimento"""
        return [
            {
                "id": "mock_001",
                "descricao": "iFood - Almoco",
                "valor": 45.90,
                "data": datetime.now().isoformat(),
                "status": "approved",
                "tipo": "saida",
                "categoria": "Alimentacao",
                "payer_email": "user@email.com",
                "payment_method": "pix"
            },
            {
                "id": "mock_002",
                "descricao": "Uber - Trabalho",
                "valor": 28.50,
                "data": (datetime.now() - timedelta(days=1)).isoformat(),
                "status": "approved",
                "tipo": "saida",
                "categoria": "Transporte",
                "payer_email": "user@email.com",
                "payment_method": "credit_card"
            },
            {
                "id": "mock_003",
                "descricao": "Netflix",
                "valor": 55.90,
                "data": (datetime.now() - timedelta(days=5)).isoformat(),
                "status": "approved",
                "tipo": "saida",
                "categoria": "Lazer",
                "payer_email": "user@email.com",
                "payment_method": "credit_card"
            }
        ]
