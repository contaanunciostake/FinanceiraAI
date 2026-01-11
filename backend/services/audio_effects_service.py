"""
Serviço de Efeitos de Áudio Profissionais
Adiciona efeitos como flanger, reverb, chorus para voz masterizada
Usa miniaudio para decodificação e numpy para processamento
"""

import io
import numpy as np
from typing import Optional
import subprocess
import tempfile
import os


class AudioEffectsService:
    """
    Processador de áudio para adicionar efeitos profissionais
    Transforma áudio simples em som masterizado de estúdio
    """

    def __init__(self):
        self.sample_rate = 44100  # Hz

    def aplicar_efeitos_completos(self, audio_bytes: bytes, preset: str = "profissional") -> bytes:
        """
        Aplica conjunto de efeitos baseado em preset

        Presets:
        - profissional: Reverb sutil + EQ + Compressão (padrão)
        - futurista: Flanger + Delay + Reverb (mais robótico)
        - misterioso: Reverb longo + Chorus sutil
        - impactante: Compressão forte + EQ agressivo
        """
        try:
            import miniaudio

            # Decodificar MP3 para samples
            decoded = miniaudio.decode(audio_bytes, output_format=miniaudio.SampleFormat.FLOAT32)
            samples = np.array(decoded.samples, dtype=np.float32)

            # Se stereo, converter para mono
            if decoded.nchannels == 2:
                samples = samples.reshape(-1, 2).mean(axis=1)

            self.sample_rate = decoded.sample_rate

            if preset == "futurista":
                # Efeito mais robótico/digital
                samples = self._aplicar_flanger(samples, depth=0.003, rate=0.4)
                samples = self._aplicar_delay(samples, delay_ms=60, feedback=0.25)
                samples = self._aplicar_reverb(samples, decay=0.35, mix=0.18)
            elif preset == "misterioso":
                # Som misterioso e envolvente
                samples = self._aplicar_reverb(samples, decay=0.5, mix=0.25)
                samples = self._aplicar_chorus(samples, depth=0.002, rate=0.6)
            elif preset == "impactante":
                # Som poderoso e presente
                samples = self._aplicar_compressao(samples, threshold=0.5, ratio=4)
                samples = self._aplicar_eq_presenca(samples)
                samples = self._aplicar_reverb(samples, decay=0.2, mix=0.1)
            else:  # profissional (padrão)
                # Som limpo e profissional
                samples = self._aplicar_eq_presenca(samples)
                samples = self._aplicar_compressao(samples, threshold=0.6, ratio=2)
                samples = self._aplicar_reverb(samples, decay=0.25, mix=0.12)

            # Normalizar para evitar clipping
            samples = self._normalizar(samples)

            # Converter de volta para MP3 usando miniaudio
            return self._samples_to_mp3(samples, self.sample_rate)

        except Exception as e:
            print(f"Erro ao aplicar efeitos: {e}")
            import traceback
            traceback.print_exc()
            return audio_bytes  # Retorna original se falhar

    def _samples_to_mp3(self, samples: np.ndarray, sample_rate: int) -> bytes:
        """Converte samples numpy para MP3 usando pydub/ffmpeg ou retorna WAV compativel"""
        import struct

        # Garantir que está no range correto
        samples = np.clip(samples, -1.0, 1.0)

        # Converter para int16
        audio_data = (samples * 32767).astype(np.int16)

        # Criar arquivo WAV em memória primeiro
        wav_buffer = io.BytesIO()

        # Parâmetros do WAV
        num_channels = 1
        sample_width = 2  # 16 bits
        num_samples = len(audio_data)
        data_size = num_samples * sample_width

        # Escrever header WAV
        wav_buffer.write(b'RIFF')
        wav_buffer.write(struct.pack('<I', 36 + data_size))
        wav_buffer.write(b'WAVE')
        wav_buffer.write(b'fmt ')
        wav_buffer.write(struct.pack('<I', 16))  # Subchunk1Size
        wav_buffer.write(struct.pack('<H', 1))   # AudioFormat (PCM)
        wav_buffer.write(struct.pack('<H', num_channels))
        wav_buffer.write(struct.pack('<I', sample_rate))
        wav_buffer.write(struct.pack('<I', sample_rate * num_channels * sample_width))  # ByteRate
        wav_buffer.write(struct.pack('<H', num_channels * sample_width))  # BlockAlign
        wav_buffer.write(struct.pack('<H', sample_width * 8))  # BitsPerSample
        wav_buffer.write(b'data')
        wav_buffer.write(struct.pack('<I', data_size))
        wav_buffer.write(audio_data.tobytes())

        wav_bytes = wav_buffer.getvalue()

        # Tentar converter para MP3 usando pydub (mais confiavel)
        try:
            from pydub import AudioSegment
            wav_buffer.seek(0)
            audio_segment = AudioSegment.from_wav(wav_buffer)
            mp3_buffer = io.BytesIO()
            audio_segment.export(mp3_buffer, format="mp3", bitrate="128k")
            mp3_buffer.seek(0)
            print("Audio convertido para MP3 via pydub")
            return mp3_buffer.read()
        except Exception as e:
            print(f"Pydub MP3 encoding falhou: {e}, retornando WAV")
            # Retorna WAV - navegadores modernos suportam
            return wav_bytes

    def _aplicar_flanger(self, samples: np.ndarray, depth: float = 0.002,
                          rate: float = 0.5, mix: float = 0.5) -> np.ndarray:
        """
        Aplica efeito flanger - cria som "swooshing" robótico

        depth: profundidade do efeito (0.001 - 0.01)
        rate: velocidade da modulação em Hz (0.1 - 2.0)
        mix: mistura wet/dry (0.0 - 1.0)
        """
        n_samples = len(samples)
        output = np.zeros(n_samples)

        max_delay_samples = int(depth * self.sample_rate)
        lfo_samples = np.sin(2 * np.pi * rate * np.arange(n_samples) / self.sample_rate)

        for i in range(n_samples):
            delay_samples = int((lfo_samples[i] + 1) / 2 * max_delay_samples)
            delayed_index = i - delay_samples

            if delayed_index >= 0:
                output[i] = (1 - mix) * samples[i] + mix * samples[delayed_index]
            else:
                output[i] = samples[i]

        return output

    def _aplicar_delay(self, samples: np.ndarray, delay_ms: float = 100,
                        feedback: float = 0.3, mix: float = 0.3) -> np.ndarray:
        """
        Aplica delay/echo

        delay_ms: tempo de delay em milissegundos
        feedback: quantidade de repetições (0.0 - 0.9)
        mix: mistura wet/dry
        """
        delay_samples = int(delay_ms * self.sample_rate / 1000)
        output = samples.copy()

        for i in range(delay_samples, len(samples)):
            output[i] += mix * samples[i - delay_samples]
            if i >= 2 * delay_samples:
                output[i] += mix * feedback * output[i - delay_samples]

        return output

    def _aplicar_reverb(self, samples: np.ndarray, decay: float = 0.3,
                         mix: float = 0.2) -> np.ndarray:
        """
        Aplica reverberação simples (comb filter)

        decay: tempo de decaimento (0.1 - 0.8)
        mix: mistura wet/dry (0.0 - 0.5)
        """
        # Usar múltiplos delays para simular reverb
        delays_ms = [23, 37, 47, 61, 79, 97]
        output = samples.copy()

        for delay_ms in delays_ms:
            delay_samples = int(delay_ms * self.sample_rate / 1000)
            decay_factor = decay ** (delay_ms / 100)

            delayed = np.zeros(len(samples))
            if delay_samples < len(samples):
                delayed[delay_samples:] = samples[:-delay_samples] * decay_factor
                output += delayed * mix / len(delays_ms)

        return output

    def _aplicar_chorus(self, samples: np.ndarray, depth: float = 0.002,
                         rate: float = 1.0, mix: float = 0.3) -> np.ndarray:
        """
        Aplica efeito chorus - adiciona riqueza ao som

        depth: profundidade da modulação
        rate: velocidade do LFO
        mix: mistura do efeito
        """
        n_samples = len(samples)
        output = samples.copy()
        max_delay = int(depth * self.sample_rate)

        # Criar 3 vozes com diferentes fases
        for phase_offset in [0, 2*np.pi/3, 4*np.pi/3]:
            lfo = np.sin(2 * np.pi * rate * np.arange(n_samples) / self.sample_rate + phase_offset)

            for i in range(max_delay, n_samples):
                delay = int((lfo[i] + 1) / 2 * max_delay)
                if delay > 0:
                    output[i] += samples[i - delay] * mix / 3

        return output

    def _aplicar_compressao(self, samples: np.ndarray, threshold: float = 0.5,
                             ratio: float = 4, attack_ms: float = 5,
                             release_ms: float = 50) -> np.ndarray:
        """
        Aplica compressão dinâmica - deixa o som mais consistente e potente

        threshold: nível a partir do qual comprime (0.0 - 1.0)
        ratio: taxa de compressão (1:1 a 10:1)
        """
        output = samples.copy()
        envelope = 0

        attack_coef = np.exp(-1 / (attack_ms * self.sample_rate / 1000))
        release_coef = np.exp(-1 / (release_ms * self.sample_rate / 1000))

        for i in range(len(samples)):
            input_level = abs(samples[i])

            if input_level > envelope:
                envelope = attack_coef * envelope + (1 - attack_coef) * input_level
            else:
                envelope = release_coef * envelope + (1 - release_coef) * input_level

            if envelope > threshold:
                gain_reduction = threshold + (envelope - threshold) / ratio
                gain = gain_reduction / envelope if envelope > 0 else 1
                output[i] = samples[i] * gain

        # Makeup gain
        output *= 1.0 / threshold

        return output

    def _aplicar_eq_presenca(self, samples: np.ndarray) -> np.ndarray:
        """
        Aplica EQ para dar mais presença e clareza à voz

        Boost em frequências de presença (2-5kHz)
        """
        # Filtro simples de ênfase em altas frequências
        alpha = 0.15  # Quantidade de boost
        output = samples.copy()

        for i in range(1, len(samples)):
            high_freq_component = samples[i] - samples[i-1]
            output[i] = samples[i] + alpha * high_freq_component

        return output

    def _normalizar(self, samples: np.ndarray, target_level: float = 0.9) -> np.ndarray:
        """Normaliza o áudio para evitar clipping"""
        max_val = np.max(np.abs(samples))
        if max_val > 0:
            return samples * (target_level / max_val)
        return samples


# Instância global para uso fácil
audio_effects = AudioEffectsService()
