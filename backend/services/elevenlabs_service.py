"""
ElevenLabs Service - Geração de áudio motivacional com efeitos profissionais
Integrado com Claude AI para frases contextuais humanizadas
Processamento de áudio com efeitos de estúdio
Fallback para gTTS (Google Text-to-Speech) quando ElevenLabs não disponível
"""

import os
import requests
from typing import Optional, Dict
from datetime import datetime
import random
import io

class ElevenLabsService:
    def __init__(self):
        self.api_key = os.getenv('ELEVENLABS_API_KEY')
        self.anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        # Matilda - voz profissional, conhecedora, confiante
        self.voice_id = os.getenv('ELEVENLABS_VOICE_ID', 'XrExE9yKIg1WjnnlVkGX')
        self.base_url = "https://api.elevenlabs.io/v1"

        # Preset de áudio para efeitos pós-processamento
        self.audio_preset = os.getenv('AUDIO_PRESET', 'futurista')  # profissional, futurista, misterioso, impactante

        # Configuração para controle de duração (max 15 segundos = ~35-40 palavras)
        self.max_palavras = 40

    def _gerar_frase_contextual_claude(self, dados: Dict) -> str:
        """
        Usa Claude AI para gerar frase VIRAL contextual
        Baseada em tendências TikTok/Instagram/YouTube Shorts
        Máximo 15 segundos de áudio, nunca corta frases no meio
        """
        if not self.anthropic_key:
            return self._gerar_frase_fallback(dados)

        nome = dados.get('nome_usuario', 'parceiro')
        saldo = dados.get('saldo_liquido', 0)
        meta = dados.get('meta', 1000000)
        progresso = min(100, (saldo / meta) * 100) if meta > 0 else 0
        falta = max(0, meta - saldo)

        # Formatação amigável dos valores
        if saldo >= 1000000:
            saldo_texto = f"{saldo/1000000:.1f} milhão" if saldo < 2000000 else f"{saldo/1000000:.1f} milhões"
        elif saldo >= 1000:
            saldo_texto = f"{saldo/1000:.0f} mil"
        else:
            saldo_texto = f"{saldo:.0f} reais"

        if falta >= 1000000:
            falta_texto = f"{falta/1000000:.1f} milhão" if falta < 2000000 else f"{falta/1000000:.1f} milhões"
        elif falta >= 1000:
            falta_texto = f"{falta/1000:.0f} mil"
        else:
            falta_texto = f"{falta:.0f} reais"

        prompt = f"""Você é especialista em conteúdo viral brasileiro para TikTok, Instagram Reels e YouTube Shorts.

CONTEXTO DO VÍDEO:
- Pessoa filmando vista de lugar rico (cobertura, carro de luxo, viagem)
- Abre o app FinanceiraAI mostrando o patrimônio
- A frase que você criar será narrada por uma voz feminina doce e animada
- O vídeo precisa VIRALIZAR

DADOS FINANCEIROS REAIS PARA CONTEXTUALIZAR:
- Nome: {nome}
- Patrimônio: R$ {saldo:,.2f} ({saldo_texto})
- Meta: um milhão
- Progresso: {progresso:.0f}%
- Falta: {falta_texto}

TENDÊNCIAS VIRAIS 2024/2025 QUE VOCÊ DEVE USAR:
- "Silêncio é poder" / "Quiet luxury" / "Old money aesthetic"
- "Enquanto você [X], eu [Y]" (contraste)
- "POV: você finalmente entendeu que..."
- "Não é sorte, é estratégia"
- "Mentalidade milionária" / "Disciplina sobre motivação"
- Frases curtas e impactantes que grudam na cabeça
- Tom confiante mas não arrogante
- Vulnerabilidade estratégica ("comecei do zero")

REGRAS ABSOLUTAS:
1. MÁXIMO 30 palavras (12-15 segundos de áudio)
2. NUNCA corte frases no meio - cada frase COMPLETA
3. Português brasileiro natural, informal mas elegante
4. Números por extenso (cento e cinquenta mil, não 150k)
5. SEMPRE diferente - NUNCA repita estruturas
6. Crie CONEXÃO EMOCIONAL com quem assiste
7. Termine com frase de impacto que faz a pessoa salvar o vídeo
8. NÃO use emojis
9. NÃO use hashtags

GATILHOS EMOCIONAIS PARA VIRALIZAR:
- Aspiracional (as pessoas querem isso)
- Identificação (já passei por isso)
- Curiosidade (como ele conseguiu?)
- Urgência (preciso começar agora)

EXEMPLOS DE ESTRUTURAS VIRAIS (use como inspiração, NÃO copie):
- "Cento e cinquenta mil. Construídos em silêncio. Enquanto criticavam, eu investia. O milhão não é sonho, é matemática."
- "Olha esse número. {saldo_texto}. Há dois anos era zero. A diferença? Parei de dar desculpa e comecei a dar resultado."
- "Não posto carro, não posto viagem. Posto isso aqui: {saldo_texto} reais. Porque isso ninguém pode tirar de mim."

Gere UMA frase viral única e impactante. Seja criativo. Surpreenda."""

        try:
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": self.anthropic_key,
                    "anthropic-version": "2023-06-01"
                },
                json={
                    "model": "claude-3-haiku-20240307",
                    "max_tokens": 150,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                texto = result.get("content", [{}])[0].get("text", "").strip()
                # Remove aspas se existirem
                texto = texto.strip('"\'')
                if texto:
                    return texto
            else:
                print(f"Erro Claude API: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"Erro ao chamar Claude API: {e}")

        return self._gerar_frase_fallback(dados)

    def _gerar_frase_fallback(self, dados: Dict) -> str:
        """31 frases persuasivas, reflexivas e humanizadas - uma pra cada dia"""
        nome = dados.get('nome_usuario', 'parceiro')
        saldo = dados.get('saldo_liquido', 0)
        meta = dados.get('meta', 1000000)
        progresso = min(100, (saldo / meta) * 100) if meta > 0 else 0
        falta = max(0, meta - saldo)

        saldo_texto = self.numero_por_extenso(saldo, resumido=True)
        falta_texto = self.numero_por_extenso(falta, resumido=True)
        prog = int(progresso)

        frases = [
            # Dia 1 - Reflexão sobre o caminho
            f"{nome}, para um segundo e olha esse número: {saldo_texto}. Isso não caiu do céu. Cada centavo aí representa uma decisão que você tomou certo. Continua nesse ritmo que o milhão é questão de tempo.",

            # Dia 2 - Mentalidade de longo prazo
            f"Sabe o que separa quem chega no milhão de quem só sonha? Paciência. Você tá em {saldo_texto}, {prog} por cento do caminho. Não é sobre velocidade, é sobre não parar.",

            # Dia 3 - Comparação com o passado
            f"Lembra quando você achava que nunca ia conseguir juntar dinheiro? Olha onde você tá agora: {saldo_texto}. A pessoa que você era ontem estaria orgulhosa de ver isso.",

            # Dia 4 - Foco no processo
            f"{nome}, esquece o milhão por um segundo. Foca no hoje. {saldo_texto} é o resultado de você fazer o certo todos os dias. O milhão é só consequência.",

            # Dia 5 - Realidade vs desculpas
            f"Enquanto a maioria tá dando desculpa, você tá construindo. {saldo_texto} na conta. Silêncio no processo, barulho no resultado. Esse é o caminho.",

            # Dia 6 - Perspectiva
            f"Coloca em perspectiva: {prog} por cento do seu primeiro milhão já tá garantido. Faltam {falta_texto}. Parece muito? Há um tempo atrás você achava que {saldo_texto} era impossível também.",

            # Dia 7 - Disciplina
            f"Não é motivação que te trouxe até aqui, {nome}. É disciplina. {saldo_texto} construídos com consistência. Motivação vai e volta, mas seus números só sobem.",

            # Dia 8 - Mentalidade de rico
            f"Rico não é quem ganha muito, é quem guarda com inteligência. Você tá provando isso: {saldo_texto} acumulados. Mentalidade de milionário ativada.",

            # Dia 9 - O poder do tempo
            f"Tempo é seu maior aliado agora. Cada mês que passa, {saldo_texto} vira mais. Juros compostos trabalhando pra você enquanto você dorme. Isso é liberdade sendo construída.",

            # Dia 10 - Gratidão e ambição
            f"{nome}, gratidão por {saldo_texto} não significa acomodação. Dá pra agradecer e ainda querer mais. O milhão tá a {falta_texto} de distância. Bora.",

            # Dia 11 - Comparação social
            f"Enquanto uns postam vida de rico que não têm, você constrói riqueza de verdade em silêncio. {saldo_texto} reais. Isso aqui é real, não é fachada.",

            # Dia 12 - Consistência
            f"Sabe qual é o segredo? Não tem segredo. É fazer o básico todo dia. Você tá fazendo, e o resultado tá aí: {saldo_texto}. Simples assim.",

            # Dia 13 - Autoconfiança
            f"{nome}, confia no processo. Você já provou que consegue chegar em {saldo_texto}. O resto é só repetir o que já sabe fazer. O milhão é inevitável.",

            # Dia 14 - Sacrifícios
            f"Cada não que você disse pra um gasto idiota virou um sim pro seu futuro. {saldo_texto} de provas. Sacrifício hoje, liberdade amanhã.",

            # Dia 15 - Metade do mês
            f"Metade do mês e você continua firme. {saldo_texto} no patrimônio, {prog} por cento do milhão. Consistência é a palavra. Segue o jogo.",

            # Dia 16 - Visão de futuro
            f"Fecha os olhos e imagina você com um milhão na conta. Agora abre e olha: {saldo_texto}. Você já tá no caminho. Não é sonho, é plano em execução.",

            # Dia 17 - Paciência
            f"Ansiedade é inimiga da riqueza, {nome}. Respira. {saldo_texto} já são seus. O resto vem no tempo certo. Pressa é pra quem não tem estratégia.",

            # Dia 18 - Independência
            f"Cada real nesses {saldo_texto} é um passo pra depender menos dos outros. Liberdade financeira não é luxo, é paz. E você tá construindo isso.",

            # Dia 19 - Mentalidade de crescimento
            f"Quem você era há um ano não acreditaria nesses {saldo_texto}. Quem você vai ser daqui um ano não vai acreditar onde chegou. Continua evoluindo.",

            # Dia 20 - Foco
            f"{nome}, o barulho lá fora é grande, mas seu foco é maior. {saldo_texto} de prova que você sabe onde quer chegar. Ignora o resto e segue.",

            # Dia 21 - Três semanas
            f"Mais uma semana de disciplina. {saldo_texto} no patrimônio. Não é sobre ser perfeito, é sobre não desistir. Você tá mandando bem demais.",

            # Dia 22 - Propósito
            f"Por que você quer o milhão? Segurança? Liberdade? Opções? Seja o que for, {saldo_texto} já são um pedaço disso. O propósito mantém você no jogo.",

            # Dia 23 - Realidade
            f"Vou ser direto: {saldo_texto} é muito dinheiro. Não diminui isso. A maioria não tem nem metade. Valoriza o caminho enquanto busca mais.",

            # Dia 24 - Hábitos
            f"Seus hábitos te trouxeram até {saldo_texto}. Não muda o que tá funcionando. Só continua. O milhão é hábito repetido mil vezes.",

            # Dia 25 - Quase fim do mês
            f"Reta final do mês, {nome}. Patrimônio em {saldo_texto}. Olha pra trás e vê o quanto você evoluiu. Agora imagina daqui um ano. Poderoso.",

            # Dia 26 - Legado
            f"Isso que você tá construindo, esses {saldo_texto}, é maior que você. É segurança pra quem você ama. É legado. Continua por eles também.",

            # Dia 27 - Superação
            f"Quantas vezes você achou que não ia dar conta? E mesmo assim, tá aqui: {saldo_texto} acumulados. Você é mais forte do que pensa.",

            # Dia 28 - Clareza
            f"{nome}, clareza é poder. Você sabe exatamente onde tá: {saldo_texto}, {prog} por cento do milhão. A maioria nem sabe quanto gasta. Você tá no controle.",

            # Dia 29 - Quase lá
            f"Faltam {falta_texto} pro milhão. Parece muito? Divide pelo tempo. Divide pelo esforço. De repente não é tão longe assim. Você consegue.",

            # Dia 30 - Celebração
            f"Não espera o milhão pra comemorar. Comemora {saldo_texto}. Comemora cada passo. A jornada também merece reconhecimento, {nome}.",

            # Dia 31 - Fechamento
            f"Fim do mês. {saldo_texto} no patrimônio. Mais um mês de consistência. Mais um mês mais perto do milhão. Orgulho de você. Mês que vem a gente continua."
        ]

        # Usa o dia do mês para selecionar a frase (1-31)
        from datetime import datetime
        dia = datetime.now().day
        indice = (dia - 1) % len(frases)

        return frases[indice]

    def numero_por_extenso(self, numero: float, resumido: bool = False) -> str:
        """
        Converte numero em texto por extenso otimizado para TTS em pt-BR
        Se resumido=True, usa formato mais curto (ex: "45 mil" ao inves de "quarenta e cinco mil")
        """
        # Para valores grandes, usar formato mais natural para fala
        if resumido and numero >= 1000:
            if numero >= 1000000:
                milhoes = numero / 1000000
                if milhoes == int(milhoes):
                    return f"{int(milhoes)} milhão" if int(milhoes) == 1 else f"{int(milhoes)} milhões"
                return f"{milhoes:.1f} milhões".replace('.', ' vírgula ')
            elif numero >= 1000:
                milhares = numero / 1000
                if milhares == int(milhares):
                    return f"{int(milhares)} mil"
                return f"{milhares:.1f} mil".replace('.', ' vírgula ')

        unidades = ['', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove']
        especiais = ['dez', 'onze', 'doze', 'treze', 'quatorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove']
        dezenas = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa']
        centenas = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos', 'oitocentos', 'novecentos']

        def extenso_ate_999(n: int) -> str:
            if n == 0:
                return ''
            if n == 100:
                return 'cem'
            resultado = []
            if n >= 100:
                resultado.append(centenas[n // 100])
                n = n % 100
                if n > 0:
                    resultado.append('e')
            if n >= 20:
                resultado.append(dezenas[n // 10])
                n = n % 10
                if n > 0:
                    resultado.append('e')
                    resultado.append(unidades[n])
            elif n >= 10:
                resultado.append(especiais[n - 10])
            elif n > 0:
                resultado.append(unidades[n])
            return ' '.join(resultado)

        def extenso_milhares(n: int) -> str:
            if n == 0:
                return 'zero'
            partes = []
            if n >= 1000000:
                milhoes = n // 1000000
                n = n % 1000000
                if milhoes == 1:
                    partes.append('um milhão')
                else:
                    partes.append(f'{extenso_ate_999(milhoes)} milhões')
            if n >= 1000:
                milhares = n // 1000
                n = n % 1000
                if milhares == 1:
                    partes.append('mil')
                else:
                    partes.append(f'{extenso_ate_999(milhares)} mil')
            if n > 0:
                partes.append(extenso_ate_999(n))
            if len(partes) == 0:
                return 'zero'
            elif len(partes) == 1:
                return partes[0]
            else:
                if partes[-1] and (partes[-1].startswith('e ') or
                    any(partes[-1].startswith(x) for x in ['um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove', 'dez', 'onze', 'doze', 'cento', 'cem'])):
                    return ', '.join(partes[:-1]) + ' e ' + partes[-1]
                return ' e '.join(partes)

        reais = int(numero)
        centavos = round((numero - reais) * 100)
        texto = []
        if reais > 0:
            extenso_reais = extenso_milhares(reais)
            if reais == 1:
                texto.append(f'{extenso_reais} real')
            else:
                texto.append(f'{extenso_reais} reais')
        if centavos > 0:
            extenso_centavos = extenso_milhares(centavos)
            if reais > 0:
                texto.append('e')
            if centavos == 1:
                texto.append(f'{extenso_centavos} centavo')
            else:
                texto.append(f'{extenso_centavos} centavos')
        if not texto:
            return 'zero reais'
        return ' '.join(texto)

    def gerar_relatorio_audio_viral(self, db_session, dados: Dict, aplicar_efeitos: bool = True) -> Optional[bytes]:
        """
        Gera áudio motivacional usando frases virais do banco de dados
        Com efeitos de áudio profissionais para som de estúdio
        """
        from services.viral_phrases_service import ViralPhrasesService

        if not self.api_key:
            print("ElevenLabs API Key não configurada")
            return None

        viral_service = ViralPhrasesService()

        # Gerar roteiro com frases virais
        roteiro = viral_service.gerar_roteiro_completo(db_session, dados)
        texto_completo = roteiro["roteiro_completo"]

        # Gerar áudio base
        audio_bytes = self._gerar_audio_base(texto_completo)

        if audio_bytes and aplicar_efeitos:
            audio_bytes = self._aplicar_efeitos_audio(audio_bytes)

        return audio_bytes

    def gerar_relatorio_audio(self, dados: Dict, aplicar_efeitos: bool = True) -> Optional[bytes]:
        """
        Gera áudio motivacional usando Claude AI para frases contextuais
        Frases humanizadas, máximo 15 segundos, nunca corta no meio
        """
        # Usar Claude AI para gerar frase contextual humanizada
        texto_completo = self._gerar_frase_contextual_claude(dados)

        print(f"Texto gerado: {texto_completo}")
        print(f"Palavras: {len(texto_completo.split())}")

        # Gerar áudio
        audio_bytes = self._gerar_audio_base(texto_completo)

        # Só aplicar efeitos se NÃO for áudio gTTS (gTTS já é MP3 e não precisa conversão)
        if audio_bytes and aplicar_efeitos and not getattr(self, '_is_gtts_audio', False):
            audio_bytes = self._aplicar_efeitos_audio(audio_bytes)

        return audio_bytes

    def _frase_hook(self) -> str:
        """Ganchos virais para início (primeiros 3 segundos)"""
        frases = [
            "Presta atenção nesse número.",
            "Olha esse patrimônio.",
            "Isso aqui é real.",
            "Resultado de disciplina.",
            "Enquanto você dorme, isso cresce.",
            "Silêncio é poder.",
            "Zero desculpas.",
        ]
        return random.choice(frases)

    def _frase_abertura(self) -> str:
        """Frases de abertura impactantes"""
        frases = [
            "Seu relatório chegou.",
            "Hora dos números.",
            "Atualização do patrimônio.",
            "Resultado consolidado.",
            "Análise pronta.",
            "Os números não mentem.",
        ]
        return random.choice(frases)

    def _frase_saldo(self, saldo: float, nome: str) -> str:
        """Frase do saldo - viral e direta"""
        saldo_texto = self.numero_por_extenso(saldo, resumido=True)
        templates = [
            f"{nome}. Patrimônio: {saldo_texto} reais.",
            f"Saldo atual: {saldo_texto}. Construído em silêncio.",
            f"{saldo_texto}. Cada centavo com propósito.",
            f"Conta mostrando {saldo_texto}. Real.",
        ]
        return random.choice(templates)

    def _frase_meta(self, falta: float, progresso: float) -> str:
        """Frase sobre a meta - impactante"""
        falta_texto = self.numero_por_extenso(falta, resumido=True)
        templates = [
            f"Meta um milhão. Faltam {falta_texto}. {int(progresso)} por cento.",
            f"Rumo ao milhão. {int(progresso)} por cento. Inevitável.",
            f"Cada dia mais perto. {int(progresso)} por cento pro milhão.",
            f"O milhão não é sonho. É cálculo. {int(progresso)} por cento.",
        ]
        return random.choice(templates)

    def _frase_tempo(self, anos: int, meses: int) -> str:
        """Frase sobre tempo estimado"""
        if anos == 0 and meses == 0:
            return ""
        if anos > 0 and meses > 0:
            return f"Estimativa: {anos} anos e {meses} meses."
        elif anos > 0:
            return f"Estimativa: {anos} anos."
        else:
            return f"Estimativa: {meses} meses."

    def _frase_fechamento(self) -> str:
        """Frase de fechamento - viral e motivacional"""
        frases = [
            "O resultado é inevitável.",
            "Continua. Sempre.",
            "Consistência é poder.",
            "Disciplina constrói impérios.",
            "Silêncio no processo. Barulho no resultado.",
            "Mantenha o foco. Ignore o barulho.",
            "Construa em silêncio.",
            "O segredo? Não parar.",
            "Quem entende, entende.",
        ]
        return random.choice(frases)

    def _gerar_audio_gtts(self, texto: str) -> Optional[bytes]:
        """
        Fallback: Gera áudio usando gTTS (Google Text-to-Speech) - GRATUITO
        Qualidade menor que ElevenLabs mas funciona sem limites
        Retorna MP3 diretamente (não precisa de conversão)
        """
        try:
            from gtts import gTTS

            # Gerar áudio com gTTS em português brasileiro
            tts = gTTS(text=texto, lang='pt-br', slow=False)

            # Salvar em buffer de memória
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)

            print("Audio gerado via gTTS (fallback gratuito) - MP3")
            # Marcar que este audio é de gTTS (não aplicar efeitos)
            self._is_gtts_audio = True
            return audio_buffer.read()

        except Exception as e:
            print(f"Erro gTTS fallback: {e}")
            return None

    def _gerar_audio_base(self, texto: str) -> Optional[bytes]:
        """
        Gera áudio usando ElevenLabs com configurações otimizadas
        para voz profissional e impactante.
        Se ElevenLabs falhar (quota, erro, etc), usa gTTS como fallback gratuito.
        """
        # Reset flag de gTTS
        self._is_gtts_audio = False

        # Tentar ElevenLabs primeiro (se tiver API key)
        if self.api_key:
            try:
                response = requests.post(
                    f"{self.base_url}/text-to-speech/{self.voice_id}",
                    headers={
                        "Accept": "audio/mpeg",
                        "Content-Type": "application/json",
                        "xi-api-key": self.api_key
                    },
                    json={
                        "text": texto,
                        "model_id": "eleven_multilingual_v2",
                        "voice_settings": {
                            # Voz doce e animada
                            "stability": 0.40,        # Mais dinâmica/animada
                            "similarity_boost": 0.75, # Tom mais leve
                            "style": 0.60,            # Mais expressiva e animada
                            "use_speaker_boost": True # Mantém clareza
                        }
                    },
                    timeout=30
                )

                if response.status_code == 200:
                    print("Audio gerado via ElevenLabs")
                    return response.content
                else:
                    print(f"Erro ElevenLabs: {response.status_code} - {response.text}")
                    print("Tentando fallback gTTS...")

            except Exception as e:
                print(f"Erro ao chamar ElevenLabs: {e}")
                print("Tentando fallback gTTS...")

        # Fallback: usar gTTS (gratuito)
        return self._gerar_audio_gtts(texto)

    def _aplicar_efeitos_audio(self, audio_bytes: bytes) -> bytes:
        """
        Aplica efeitos de pós-processamento para som masterizado
        Efeitos: flanger sutil, reverb, compressão
        """
        try:
            from services.audio_effects_service import AudioEffectsService
            effects = AudioEffectsService()

            # Usar preset configurado ou padrão
            return effects.aplicar_efeitos_completos(audio_bytes, preset=self.audio_preset)
        except ImportError:
            print("AudioEffectsService não disponível, retornando áudio original")
            return audio_bytes
        except Exception as e:
            print(f"Erro ao aplicar efeitos: {e}")
            return audio_bytes

    def gerar_audio_saldo_simples(self, saldo: float, nome: str = "parceiro",
                                   aplicar_efeitos: bool = True) -> Optional[bytes]:
        """Gera áudio simples do saldo com efeitos"""
        saldo_extenso = self.numero_por_extenso(saldo, resumido=True)
        texto = f"{nome}. Saldo: {saldo_extenso} reais. Continua assim."

        audio_bytes = self._gerar_audio_base(texto)

        # Só aplicar efeitos se NÃO for áudio gTTS
        if audio_bytes and aplicar_efeitos and not getattr(self, '_is_gtts_audio', False):
            audio_bytes = self._aplicar_efeitos_audio(audio_bytes)

        return audio_bytes

    def gerar_audio_boas_vindas(self, nome: str = None, aplicar_efeitos: bool = True) -> Optional[bytes]:
        """Gera áudio de boas vindas motivacional com efeitos"""
        frases = [
            "Bem-vindo à Financeira AI. Seu caminho pro milhão começa aqui.",
            "Financeira AI. Onde você transforma números em conquistas.",
            "Pronto pra ver seu progresso? Vamos lá.",
            "Financeira AI. Disciplina vira patrimônio.",
        ]
        texto = random.choice(frases)
        if nome:
            texto = f"{nome}! {texto}"

        audio_bytes = self._gerar_audio_base(texto)

        # Só aplicar efeitos se NÃO for áudio gTTS
        if audio_bytes and aplicar_efeitos and not getattr(self, '_is_gtts_audio', False):
            audio_bytes = self._aplicar_efeitos_audio(audio_bytes)

        return audio_bytes

    def gerar_audio_texto(self, texto: str, aplicar_efeitos: bool = True) -> Optional[bytes]:
        """Gera áudio de texto customizado com efeitos"""
        audio_bytes = self._gerar_audio_base(texto)

        # Só aplicar efeitos se NÃO for áudio gTTS
        if audio_bytes and aplicar_efeitos and not getattr(self, '_is_gtts_audio', False):
            audio_bytes = self._aplicar_efeitos_audio(audio_bytes)

        return audio_bytes

    def set_preset(self, preset: str):
        """
        Define o preset de efeitos de áudio

        Presets disponíveis:
        - profissional: Som limpo com reverb sutil
        - futurista: Flanger + delay (som mais robótico/digital)
        - misterioso: Reverb longo + chorus
        - impactante: Compressão forte + presença
        """
        presets_validos = ["profissional", "futurista", "misterioso", "impactante"]
        if preset in presets_validos:
            self.audio_preset = preset
        else:
            print(f"Preset inválido. Use: {presets_validos}")

    # Aliases para compatibilidade
    def gerar_audio_saldo(self, saldo: float) -> Optional[bytes]:
        return self.gerar_audio_saldo_simples(saldo)

    def _gerar_audio(self, texto: str) -> Optional[bytes]:
        return self.gerar_audio_texto(texto)
