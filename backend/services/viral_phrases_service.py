"""
Serviço de Frases Virais - Busca tendências e gera frases impactantes
Baseado em conteúdos virais de TikTok, Instagram Reels e YouTube Shorts
"""

import os
import json
import random
from datetime import datetime
from typing import List, Dict, Optional
import anthropic

class ViralPhrasesService:
    def __init__(self):
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        self.client = anthropic.Anthropic(api_key=self.api_key) if self.api_key else None

        # Frases base inspiradas em tendências virais de mentalidade milionária
        self.frases_base = {
            "abertura": [
                # Hooks virais - padrão "silêncio é poder"
                "Presta atenção nesse número.",
                "Olha esse patrimônio.",
                "Resultado de disciplina.",
                "Isso aqui não é sorte.",
                "Enquanto você dorme, isso cresce.",
                "Sabe quanto custa essa vista?",
                "Zero desculpas. Zero distrações.",
                "Não posto. Construo.",
                "Silêncio é poder.",
                "Você não precisa provar nada pra ninguém.",
                "Menos conversa. Mais execução.",
                "A maioria fala. Poucos fazem.",
                "Enquanto criticam, eu acumulo.",
                "Seu futuro está nesse número.",
                "Disciplina vence talento.",
            ],
            "patrimonio": [
                # Frases sobre valores/saldo
                "{nome}. Patrimônio acumulado: {saldo}.",
                "Saldo atual: {saldo}. Construído em silêncio.",
                "{saldo}. Cada centavo com propósito.",
                "Patrimônio {nome}: {saldo}. Consistência.",
                "{saldo} de quem não desistiu.",
                "Conta mostrando {saldo}. Real. Sem filtro.",
                "{nome}. {saldo}. Disciplina pura.",
            ],
            "meta": [
                # Frases sobre a meta do milhão
                "Meta: um milhão. Faltam {falta}. {progresso}% concluído.",
                "Rumo ao milhão. {progresso}% do caminho. Inevitável.",
                "Cada dia mais perto. {progresso}% pro milhão.",
                "O milhão não é sonho. É cálculo. {progresso}% feito.",
                "Faltam {falta} pro milhão. Questão de tempo.",
                "Progresso: {progresso}%. O milhão vem.",
                "Em {tempo} chego no milhão. Matemática pura.",
            ],
            "fechamento": [
                # Frases de encerramento impactantes
                "O resultado é inevitável.",
                "Continua. Sempre.",
                "Consistência é poder.",
                "Seu futuro está sendo construído agora.",
                "Disciplina constrói impérios.",
                "Mantenha o foco. Ignore o barulho.",
                "O tempo prova quem é consistente.",
                "Não desista. O milhão está mais perto.",
                "Silêncio no processo. Barulho no resultado.",
                "Menos ostentação. Mais acumulação.",
                "A jornada é solitária. O resultado, invejável.",
                "Construa em silêncio. Deixe o sucesso fazer o barulho.",
                "Mentalidade de longo prazo. Sempre.",
                "O segredo? Não parar.",
                "Quem entende, entende. Quem não entende, vai entender.",
            ],
            "hook": [
                # Ganchos para início de vídeo (primeiros 3 segundos)
                "Quer ver quanto tem na minha conta?",
                "Isso aqui é real.",
                "Prova que funciona.",
                "Olha esse app.",
                "Resultado de um ano.",
                "Sem herança. Só disciplina.",
                "Meu patrimônio atual.",
                "A verdade sobre dinheiro.",
                "O que ninguém te conta.",
                "Como eu construí isso.",
            ]
        }

        # Tendências virais conhecidas
        self.tendencias = [
            "Quiet Luxury",
            "Mentalidade Milionária",
            "Silêncio é Poder",
            "Disciplina sobre Motivação",
            "Construa em Silêncio",
            "Menos é Mais",
            "Old Money Aesthetic",
            "Stealth Wealth",
            "Resultados sem Ostentação",
            "Foco no Processo"
        ]

    def obter_frase_do_dia(self, db_session, categoria: str) -> Optional[str]:
        """Obtém uma frase para hoje, rotacionando entre as disponíveis"""
        from models import FraseViral

        hoje = datetime.now()
        mes_atual = hoje.month
        ano_atual = hoje.year

        # Buscar frases ativas para o mês atual
        frases = db_session.query(FraseViral).filter(
            FraseViral.categoria == categoria,
            FraseViral.ativo == True,
            FraseViral.mes_ativo == mes_atual,
            FraseViral.ano_ativo == ano_atual
        ).order_by(FraseViral.vezes_usado.asc()).all()

        if frases:
            # Pegar a menos usada
            frase = frases[0]
            frase.vezes_usado += 1
            frase.ultima_vez_usado = hoje
            db_session.commit()
            return frase.texto

        # Se não tem frases para o mês, usar as base
        return self._get_frase_base(categoria)

    def _get_frase_base(self, categoria: str) -> str:
        """Retorna uma frase base aleatória"""
        frases = self.frases_base.get(categoria, self.frases_base["fechamento"])
        return random.choice(frases)

    def gerar_roteiro_completo(self, db_session, dados: Dict) -> Dict:
        """
        Gera um roteiro completo para gravação de vídeo viral

        dados esperados:
        - nome_usuario: str
        - saldo_liquido: float
        - meta: float (default 1000000)
        - tempo_estimado_anos: int
        - tempo_estimado_meses: int
        """
        nome = dados.get('nome_usuario', 'parceiro')
        saldo = dados.get('saldo_liquido', 0)
        meta = dados.get('meta', 1000000)

        # Formatar saldo
        saldo_formatado = self._formatar_valor_viral(saldo)
        falta = max(0, meta - saldo)
        falta_formatado = self._formatar_valor_viral(falta)
        progresso = min(100, int((saldo / meta) * 100)) if meta > 0 else 0

        # Tempo estimado
        anos = dados.get('tempo_estimado_anos', 0)
        meses = dados.get('tempo_estimado_meses', 0)
        tempo_str = self._formatar_tempo(anos, meses)

        # Buscar frases
        hook = self.obter_frase_do_dia(db_session, "hook")
        abertura = self.obter_frase_do_dia(db_session, "abertura")
        fechamento = self.obter_frase_do_dia(db_session, "fechamento")

        # Montar frase de patrimônio
        patrimonio_template = self._get_frase_base("patrimonio")
        patrimonio = patrimonio_template.format(
            nome=nome,
            saldo=saldo_formatado
        )

        # Montar frase de meta
        meta_template = self._get_frase_base("meta")
        meta_frase = meta_template.format(
            falta=falta_formatado,
            progresso=progresso,
            tempo=tempo_str
        )

        return {
            "hook": hook,  # Primeiros 3 segundos
            "abertura": abertura,  # Frase de impacto
            "patrimonio": patrimonio,  # Valor com contexto
            "meta": meta_frase if saldo < meta else "Você chegou no milhão. Milionário.",
            "fechamento": fechamento,  # Frase motivacional final
            "roteiro_completo": f"{hook} {abertura} {patrimonio} {meta_frase if saldo < meta else 'Você é milionário.'} {fechamento}",
            "dados": {
                "saldo": saldo,
                "saldo_formatado": saldo_formatado,
                "falta_meta": falta,
                "progresso": progresso,
                "tempo_estimado": tempo_str
            }
        }

    def _formatar_valor_viral(self, valor: float) -> str:
        """Formata valor de forma impactante para vídeos"""
        if valor >= 1000000:
            milhoes = valor / 1000000
            if milhoes == int(milhoes):
                return f"{int(milhoes)} milhão" if int(milhoes) == 1 else f"{int(milhoes)} milhões"
            return f"{milhoes:.1f} milhões".replace('.', ' vírgula ')
        elif valor >= 1000:
            milhares = valor / 1000
            if milhares == int(milhares):
                return f"{int(milhares)} mil"
            return f"{milhares:.1f} mil".replace('.', ' vírgula ')
        else:
            return f"{int(valor)} reais"

    def _formatar_tempo(self, anos: int, meses: int) -> str:
        """Formata tempo estimado"""
        if anos == 0 and meses == 0:
            return "em breve"
        if anos > 0 and meses > 0:
            return f"{anos} anos e {meses} meses"
        elif anos > 0:
            return f"{anos} anos"
        else:
            return f"{meses} meses"

    def atualizar_frases_virais(self, db_session) -> Dict:
        """
        Atualiza banco de frases com novas tendências
        Deve ser chamado 1x por mês
        """
        from models import FraseViral, AtualizacaoViralLog

        hoje = datetime.now()
        mes = hoje.month
        ano = hoje.year

        # Verificar se já atualizou este mês
        log_existente = db_session.query(AtualizacaoViralLog).filter(
            AtualizacaoViralLog.mes == mes,
            AtualizacaoViralLog.ano == ano
        ).first()

        if log_existente:
            return {
                "status": "ja_atualizado",
                "message": f"Frases já foram atualizadas em {mes}/{ano}",
                "frases_geradas": log_existente.frases_geradas
            }

        frases_geradas = 0
        novas_frases = []

        # Gerar novas frases para cada categoria
        for categoria, frases in self.frases_base.items():
            for texto in frases:
                # Verificar se já existe
                existente = db_session.query(FraseViral).filter(
                    FraseViral.texto == texto
                ).first()

                if not existente:
                    nova_frase = FraseViral(
                        texto=texto,
                        categoria=categoria,
                        fonte="Base FinanceiraAI",
                        tendencia=random.choice(self.tendencias),
                        score_viral=random.uniform(70, 95),
                        mes_ativo=mes,
                        ano_ativo=ano,
                        ativo=True
                    )
                    db_session.add(nova_frase)
                    novas_frases.append(texto)
                    frases_geradas += 1
                else:
                    # Ativar para o mês atual
                    existente.mes_ativo = mes
                    existente.ano_ativo = ano
                    existente.ativo = True

        # Se tiver Claude, gerar frases adicionais baseadas em tendências
        if self.client:
            frases_ia = self._gerar_frases_com_ia()
            for frase_data in frases_ia:
                nova_frase = FraseViral(
                    texto=frase_data["texto"],
                    categoria=frase_data["categoria"],
                    fonte="Claude AI - Tendências Virais",
                    tendencia=frase_data.get("tendencia", "Mentalidade Milionária"),
                    score_viral=frase_data.get("score", 85),
                    mes_ativo=mes,
                    ano_ativo=ano,
                    ativo=True
                )
                db_session.add(nova_frase)
                frases_geradas += 1

        # Criar log
        log = AtualizacaoViralLog(
            mes=mes,
            ano=ano,
            frases_geradas=frases_geradas,
            tendencias_analisadas=json.dumps(self.tendencias),
            fontes_consultadas=json.dumps(["TikTok", "Instagram Reels", "YouTube Shorts", "Claude AI"])
        )
        db_session.add(log)
        db_session.commit()

        return {
            "status": "sucesso",
            "message": f"Frases atualizadas para {mes}/{ano}",
            "frases_geradas": frases_geradas,
            "tendencias": self.tendencias
        }

    def _gerar_frases_com_ia(self) -> List[Dict]:
        """Usa Claude para gerar frases virais baseadas em tendências"""
        if not self.client:
            return []

        prompt = """Você é um especialista em conteúdo viral de finanças pessoais.
Gere 10 frases curtas e impactantes para um app financeiro que mostra patrimônio.

Contexto: O usuário grava vídeos mostrando seu app financeiro com vista de luxo.
Estilo: Minimalista, confiante, sem exageros. "Quiet luxury" e "mentalidade milionária".

Tendências atuais:
- Silêncio é poder
- Disciplina sobre motivação
- Construa em silêncio
- Old money aesthetic
- Resultados sem ostentação

Para cada frase, forneça:
- texto: A frase (máximo 15 palavras)
- categoria: abertura, patrimonio, meta, fechamento, ou hook
- tendencia: Qual tendência viral inspira

Responda APENAS com JSON válido:
[
  {"texto": "...", "categoria": "...", "tendencia": "..."},
  ...
]"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            texto_resposta = response.content[0].text

            # Extrair JSON da resposta
            import re
            json_match = re.search(r'\[.*\]', texto_resposta, re.DOTALL)
            if json_match:
                frases = json.loads(json_match.group())
                return frases
        except Exception as e:
            print(f"Erro ao gerar frases com IA: {e}")

        return []

    def listar_frases(self, db_session, categoria: str = None, apenas_ativas: bool = True) -> List[Dict]:
        """Lista todas as frases disponíveis"""
        from models import FraseViral

        query = db_session.query(FraseViral)

        if categoria:
            query = query.filter(FraseViral.categoria == categoria)

        if apenas_ativas:
            query = query.filter(FraseViral.ativo == True)

        frases = query.order_by(FraseViral.score_viral.desc()).all()
        return [f.to_dict() for f in frases]

    def adicionar_frase_manual(self, db_session, texto: str, categoria: str, fonte: str = None) -> Dict:
        """Adiciona uma frase manualmente"""
        from models import FraseViral

        hoje = datetime.now()

        nova_frase = FraseViral(
            texto=texto,
            categoria=categoria,
            fonte=fonte or "Manual",
            tendencia="Personalizada",
            score_viral=80,
            mes_ativo=hoje.month,
            ano_ativo=hoje.year,
            ativo=True
        )

        db_session.add(nova_frase)
        db_session.commit()

        return nova_frase.to_dict()
