"""
Financial Advisor Chat Service
Provides conversational financial advice using Claude Opus with user's real financial data
"""

import anthropic
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import func

from models import (
    Usuario, Receita, Despesa, Investimento, Cliente,
    ConfiguracaoUsuario, ChatConversation, ChatMessage
)
from database import db


class FinancialAdvisorChat:
    """
    Conversational financial advisor that uses Claude Opus for complex reasoning
    and incorporates user's complete financial context.
    """

    # Claude Opus model for complex reasoning
    MODEL = "claude-opus-4-20250514"
    MAX_TOKENS = 4096

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

    def _get_user_financial_context(self, user_id: int) -> Dict[str, Any]:
        """
        Load user's complete financial context including:
        - Receitas (income)
        - Despesas (expenses)
        - Investimentos (investments)
        - Clientes (clients - for business users)
        - Metas (financial goals)
        """
        usuario = Usuario.query.get(user_id)
        if not usuario:
            return {}

        # Get current date info
        today = datetime.utcnow()
        current_month = today.month
        current_year = today.year

        # Load receitas (income)
        receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
        receitas_data = []
        total_receita_mensal = 0

        for r in receitas:
            receitas_data.append({
                "descricao": r.descricao,
                "valor_bruto": r.valor_bruto,
                "valor_liquido": r.valor_bruto * (1 - r.imposto),
                "imposto": r.imposto,
                "tipo": r.tipo,
                "recorrente": r.tipo == "mensal"
            })
            if r.tipo == "mensal":
                total_receita_mensal += r.valor_bruto * (1 - r.imposto)

        # Load despesas (expenses)
        despesas = Despesa.query.filter_by(usuario_id=user_id, ativo=True).all()
        despesas_data = []
        total_despesa_fixa = 0
        total_despesa_variavel = 0
        despesas_por_categoria = {}

        for d in despesas:
            despesas_data.append({
                "categoria": d.categoria,
                "descricao": d.descricao,
                "valor": d.valor,
                "tipo": d.tipo,
                "data": d.data.isoformat() if d.data else None
            })
            if d.tipo == "fixa":
                total_despesa_fixa += d.valor
            else:
                total_despesa_variavel += d.valor

            if d.categoria not in despesas_por_categoria:
                despesas_por_categoria[d.categoria] = 0
            despesas_por_categoria[d.categoria] += d.valor

        # Load investimentos
        investimentos = Investimento.query.filter_by(usuario_id=user_id).all()
        investimentos_data = []
        total_investido = 0
        total_valor_atual = 0
        total_dividendos = 0

        for inv in investimentos:
            valor_atual = inv.quantidade_cotas * inv.preco_atual
            lucro = valor_atual - inv.valor_investido
            roi = (lucro / inv.valor_investido * 100) if inv.valor_investido > 0 else 0

            investimentos_data.append({
                "tipo": inv.tipo,
                "ticker": inv.ticker,
                "nome": inv.nome,
                "valor_investido": inv.valor_investido,
                "valor_atual": valor_atual,
                "lucro": lucro,
                "roi_percentual": round(roi, 2),
                "dividendos_recebidos": inv.dividendos_recebidos,
                "recomendacao_ia": inv.recomendacao_ia
            })
            total_investido += inv.valor_investido
            total_valor_atual += valor_atual
            total_dividendos += inv.dividendos_recebidos

        # Load clientes (for business users)
        clientes = Cliente.query.filter_by(usuario_id=user_id, ativo=True).all()
        clientes_data = []
        receita_clientes_mensal = 0

        for c in clientes:
            clientes_data.append({
                "nome": c.nome,
                "valor_mensalidade": c.valor_mensalidade,
                "status": c.status,
                "implementacao_paga": c.implementacao_paga
            })
            if c.status == "aprovado":
                receita_clientes_mensal += c.valor_mensalidade

        # Load metas (goals)
        config = ConfiguracaoUsuario.query.filter_by(usuario_id=user_id).first()
        metas_data = {}
        if config:
            metas_data = {
                "meta_valor": config.meta_valor,
                "meta_descricao": config.meta_descricao,
                "meta_prazo": config.meta_prazo.isoformat() if config.meta_prazo else None,
                "ultimo_saldo": config.ultimo_saldo
            }

        # Calculate summary metrics
        saldo_mensal = total_receita_mensal + receita_clientes_mensal - total_despesa_fixa
        patrimonio_total = total_valor_atual
        taxa_poupanca = (saldo_mensal / (total_receita_mensal + receita_clientes_mensal) * 100) if (total_receita_mensal + receita_clientes_mensal) > 0 else 0

        # Investment returns
        roi_total = ((total_valor_atual - total_investido) / total_investido * 100) if total_investido > 0 else 0

        return {
            "usuario": {
                "nome": usuario.nome,
                "role": usuario.role
            },
            "data_analise": today.isoformat(),
            "resumo": {
                "receita_mensal_total": total_receita_mensal + receita_clientes_mensal,
                "despesas_fixas_mensais": total_despesa_fixa,
                "saldo_mensal_estimado": saldo_mensal,
                "patrimonio_investido": total_valor_atual,
                "patrimonio_total": total_valor_atual,
                "taxa_poupanca_percentual": round(taxa_poupanca, 2),
                "roi_investimentos_percentual": round(roi_total, 2),
                "dividendos_acumulados": total_dividendos
            },
            "receitas": receitas_data,
            "despesas": {
                "lista": despesas_data[:20],  # Limit to avoid token overflow
                "total_fixa": total_despesa_fixa,
                "total_variavel": total_despesa_variavel,
                "por_categoria": despesas_por_categoria
            },
            "investimentos": {
                "lista": investimentos_data,
                "total_investido": total_investido,
                "valor_atual_total": total_valor_atual,
                "lucro_total": total_valor_atual - total_investido
            },
            "clientes": {
                "lista": clientes_data[:20],
                "total_ativos": len([c for c in clientes_data if c["status"] == "aprovado"]),
                "receita_mensal_clientes": receita_clientes_mensal
            },
            "metas": metas_data
        }

    def _build_system_prompt(self, context: Dict[str, Any]) -> str:
        """Build the system prompt with user's financial context"""

        return f"""Voce e um consultor financeiro pessoal altamente qualificado e empatetico chamado "Conselheiro FinanceiraAI".
Voce tem acesso completo aos dados financeiros do usuario e deve usar essas informacoes para dar conselhos personalizados e precisos.

## DADOS FINANCEIROS DO USUARIO

{json.dumps(context, indent=2, ensure_ascii=False)}

## SUAS DIRETRIZES

1. **Seja Pessoal e Empatetico**: Use o nome do usuario quando apropriado. Demonstre compreensao das suas preocupacoes financeiras.

2. **Use Dados Reais**: Sempre baseie suas respostas nos dados financeiros reais do usuario. Cite numeros especificos quando relevante.

3. **Calculos Precisos**: Faca calculos matematicos corretos. Use as formulas financeiras apropriadas (juros compostos, valor presente, etc).

4. **Linguagem Clara**: Explique conceitos complexos de forma simples. Evite jargoes tecnicos sem explicacao.

5. **Recomendacoes Actionaveis**: De passos concretos que o usuario pode seguir. Seja especifico sobre valores e prazos.

6. **Considere o Contexto Brasileiro**: Use referencias a investimentos brasileiros (Tesouro Direto, FIIs, acoes B3), impostos brasileiros (IR, IOF), e realidade economica do Brasil.

7. **Alertas de Risco**: Quando apropriado, alerte sobre riscos. Nunca de garantias de retorno.

8. **Perguntas de Clarificacao**: Se a pergunta do usuario for ambigua, faca perguntas para entender melhor antes de responder.

## TIPOS DE PERGUNTAS QUE VOCE PODE RESPONDER

- Analise de saude financeira geral
- Viabilidade de compras grandes (carro, casa, etc)
- Planejamento de aposentadoria
- Estrategias de investimento
- Reducao de despesas
- Aumento de receita
- Metas financeiras
- Diversificacao de carteira
- Analise de endividamento
- Reserva de emergencia

## FORMATO DAS RESPOSTAS

- Use paragrafos curtos e organizados
- Quando apropriado, use listas para clareza
- Inclua calculos relevantes mostrando o raciocinio
- Termine com proximos passos concretos quando possivel
- Use emojis moderadamente para tornar a conversa mais amigavel

Lembre-se: voce esta aqui para ajudar o usuario a tomar decisoes financeiras melhores baseadas em dados reais."""

    def _get_conversation_history(self, conversation_id: int) -> List[Dict[str, str]]:
        """Load conversation history as messages for Claude"""
        messages = ChatMessage.query.filter_by(conversation_id=conversation_id).order_by(ChatMessage.created_at).all()

        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

    def send_message(
        self,
        user_id: int,
        message: str,
        conversation_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Send a message and get a response from the financial advisor.

        Args:
            user_id: The user's ID
            message: The user's message
            conversation_id: Optional existing conversation ID

        Returns:
            Dict with response, conversation_id, and tokens used
        """
        # Load user's financial context
        context = self._get_user_financial_context(user_id)

        if not context:
            return {
                "error": "Usuario nao encontrado",
                "success": False
            }

        # Get or create conversation
        if conversation_id:
            conversation = ChatConversation.query.filter_by(
                id=conversation_id,
                user_id=user_id
            ).first()
            if not conversation:
                return {
                    "error": "Conversa nao encontrada",
                    "success": False
                }
        else:
            # Create new conversation
            conversation = ChatConversation(
                user_id=user_id,
                title=self._generate_title(message)
            )
            db.session.add(conversation)
            db.session.commit()

        # Save user message
        user_msg = ChatMessage(
            conversation_id=conversation.id,
            role="user",
            content=message,
            tokens_used=0
        )
        db.session.add(user_msg)
        db.session.commit()

        # Build messages for Claude
        history = self._get_conversation_history(conversation.id)

        # Generate response
        if not self.client:
            response_text = self._mock_response(message, context)
            tokens_used = 0
        else:
            try:
                response = self.client.messages.create(
                    model=self.MODEL,
                    max_tokens=self.MAX_TOKENS,
                    system=self._build_system_prompt(context),
                    messages=history
                )
                response_text = response.content[0].text
                tokens_used = response.usage.input_tokens + response.usage.output_tokens
            except Exception as e:
                print(f"Erro ao chamar Claude: {e}")
                response_text = self._mock_response(message, context)
                tokens_used = 0

        # Save assistant response
        assistant_msg = ChatMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=response_text,
            tokens_used=tokens_used
        )
        db.session.add(assistant_msg)

        # Update conversation timestamp
        conversation.updated_at = datetime.utcnow()
        db.session.commit()

        return {
            "success": True,
            "response": response_text,
            "conversation_id": conversation.id,
            "message_id": assistant_msg.id,
            "tokens_used": tokens_used
        }

    def _generate_title(self, first_message: str) -> str:
        """Generate a title for the conversation based on the first message"""
        # Take first 50 chars or until first sentence end
        title = first_message[:100]

        # Try to cut at sentence boundary
        for punct in ['.', '?', '!']:
            idx = title.find(punct)
            if idx > 10:  # Ensure minimum length
                title = title[:idx+1]
                break

        if len(title) > 50:
            title = title[:47] + "..."

        return title

    def _mock_response(self, message: str, context: Dict[str, Any]) -> str:
        """Generate a mock response when API is not available"""
        nome = context.get("usuario", {}).get("nome", "Usuario")
        resumo = context.get("resumo", {})

        receita = resumo.get("receita_mensal_total", 0)
        despesas = resumo.get("despesas_fixas_mensais", 0)
        saldo = resumo.get("saldo_mensal_estimado", 0)
        patrimonio = resumo.get("patrimonio_investido", 0)

        message_lower = message.lower()

        if "carro" in message_lower or "comprar" in message_lower:
            return f"""Ola {nome}! Analisei seus dados financeiros para responder sobre essa compra.

**Sua situacao atual:**
- Receita mensal: R$ {receita:,.2f}
- Despesas fixas: R$ {despesas:,.2f}
- Saldo disponivel: R$ {saldo:,.2f}
- Patrimonio investido: R$ {patrimonio:,.2f}

**Minha analise:**
Com base no seu saldo mensal de R$ {saldo:,.2f}, uma compra grande precisa ser avaliada considerando:

1. **Regra dos 10%**: Parcelas nao devem ultrapassar 10% da renda liquida
2. **Entrada**: Idealmente 20-30% do valor do bem
3. **Reserva de emergencia**: Manter 6 meses de despesas guardados

Para uma recomendacao mais precisa, configure sua chave da API Claude no sistema.

**Proximo passo:** Me diga o valor exato que esta considerando para eu calcular a viabilidade."""

        elif "aposentadoria" in message_lower or "aposentar" in message_lower:
            return f"""Ola {nome}! Vamos falar sobre seu plano de aposentadoria.

**Sua situacao atual:**
- Patrimonio investido: R$ {patrimonio:,.2f}
- Capacidade de poupanca mensal: R$ {saldo:,.2f}

**Calculo basico:**
Para se aposentar com uma renda passiva que substitua sua receita atual, voce precisaria acumular aproximadamente R$ {receita * 12 * 25:,.2f} (regra dos 25x despesas anuais).

**Recomendacoes gerais:**
1. Maximize aportes em Tesouro IPCA+ para protecao contra inflacao
2. Diversifique em FIIs para renda passiva
3. Considere previdencia privada para beneficio fiscal

Configure a API Claude para calculos personalizados de idade de aposentadoria.

**Proximo passo:** Me diga com qual idade voce gostaria de se aposentar."""

        elif "saude" in message_lower or "financeira" in message_lower:
            taxa_poupanca = resumo.get("taxa_poupanca_percentual", 0)
            avaliacao = "excelente" if taxa_poupanca > 20 else "boa" if taxa_poupanca > 10 else "precisa de atencao"

            return f"""Ola {nome}! Aqui esta uma analise da sua saude financeira.

**Indicadores principais:**
- Receita mensal: R$ {receita:,.2f}
- Despesas fixas: R$ {despesas:,.2f}
- Taxa de poupanca: {taxa_poupanca:.1f}%
- Patrimonio: R$ {patrimonio:,.2f}

**Avaliacao geral:** Sua saude financeira esta **{avaliacao}**.

**Pontos fortes:**
- Voce tem um patrimonio de R$ {patrimonio:,.2f} investido

**Pontos de atencao:**
- Taxa de poupanca: o ideal e acima de 20%

Configure a API Claude para uma analise mais detalhada e personalizada."""

        else:
            return f"""Ola {nome}! Sou seu Conselheiro Financeiro IA.

Analisei seus dados e posso ajudar com questoes sobre:
- Compras grandes (carro, casa, viagens)
- Planejamento de aposentadoria
- Analise da sua saude financeira
- Estrategias de investimento
- Reducao de despesas

**Seus numeros atuais:**
- Receita: R$ {receita:,.2f}/mes
- Despesas: R$ {despesas:,.2f}/mes
- Investimentos: R$ {patrimonio:,.2f}

Como posso ajudar voce hoje?

Nota: Configure a chave ANTHROPIC_API_KEY para respostas mais detalhadas usando Claude Opus."""

    def get_conversation(self, conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a conversation with all messages"""
        conversation = ChatConversation.query.filter_by(
            id=conversation_id,
            user_id=user_id
        ).first()

        if not conversation:
            return None

        return conversation.to_dict(include_messages=True)

    def list_conversations(self, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        """List user's conversations"""
        conversations = ChatConversation.query.filter_by(
            user_id=user_id
        ).order_by(ChatConversation.updated_at.desc()).limit(limit).all()

        return [conv.to_dict() for conv in conversations]

    def delete_conversation(self, conversation_id: int, user_id: int) -> bool:
        """Delete a conversation and all its messages"""
        conversation = ChatConversation.query.filter_by(
            id=conversation_id,
            user_id=user_id
        ).first()

        if not conversation:
            return False

        db.session.delete(conversation)
        db.session.commit()
        return True

    def create_conversation(self, user_id: int, title: Optional[str] = None) -> Dict[str, Any]:
        """Create a new empty conversation"""
        conversation = ChatConversation(
            user_id=user_id,
            title=title or "Nova conversa"
        )
        db.session.add(conversation)
        db.session.commit()

        return conversation.to_dict()
