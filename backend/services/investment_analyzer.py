from typing import Dict, Any, List
from datetime import datetime
import requests

class InvestmentAnalyzer:
    """Analisador de investimentos com dados de mercado"""

    def __init__(self):
        self.base_url = "https://brapi.dev/api"

    def buscar_cotacao(self, ticker: str) -> Dict[str, Any]:
        """Busca cotacao atual de um ativo"""
        try:
            response = requests.get(f"{self.base_url}/quote/{ticker}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("results"):
                    result = data["results"][0]
                    return {
                        "ticker": ticker,
                        "preco": result.get("regularMarketPrice", 0),
                        "variacao": result.get("regularMarketChangePercent", 0),
                        "volume": result.get("regularMarketVolume", 0),
                        "abertura": result.get("regularMarketOpen", 0),
                        "maxima": result.get("regularMarketDayHigh", 0),
                        "minima": result.get("regularMarketDayLow", 0),
                        "fechamento_anterior": result.get("regularMarketPreviousClose", 0),
                        "nome": result.get("longName", ticker),
                        "setor": result.get("sector", ""),
                        "updated_at": datetime.now().isoformat()
                    }
        except Exception as e:
            print(f"Erro ao buscar cotacao {ticker}: {e}")

        return self._cotacao_mock(ticker)

    def buscar_historico(self, ticker: str, periodo: str = "1mo") -> List[Dict[str, Any]]:
        """Busca historico de cotacoes"""
        try:
            response = requests.get(
                f"{self.base_url}/quote/{ticker}",
                params={"range": periodo, "interval": "1d"},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("results") and data["results"][0].get("historicalDataPrice"):
                    return [
                        {
                            "data": datetime.fromtimestamp(h.get("date", 0)).isoformat(),
                            "abertura": h.get("open", 0),
                            "maxima": h.get("high", 0),
                            "minima": h.get("low", 0),
                            "fechamento": h.get("close", 0),
                            "volume": h.get("volume", 0)
                        }
                        for h in data["results"][0]["historicalDataPrice"]
                    ]
        except Exception as e:
            print(f"Erro ao buscar historico {ticker}: {e}")

        return []

    def calcular_roi(self, valor_investido: float, valor_atual: float) -> float:
        """Calcula ROI de um investimento"""
        if valor_investido <= 0:
            return 0
        return ((valor_atual - valor_investido) / valor_investido) * 100

    def calcular_dividend_yield(self, dividendo_anual: float, preco_acao: float) -> float:
        """Calcula dividend yield"""
        if preco_acao <= 0:
            return 0
        return (dividendo_anual / preco_acao) * 100

    def calcular_preco_medio(self, compras: List[Dict[str, Any]]) -> float:
        """Calcula preco medio de multiplas compras"""
        total_valor = sum(c.get("quantidade", 0) * c.get("preco", 0) for c in compras)
        total_quantidade = sum(c.get("quantidade", 0) for c in compras)

        if total_quantidade <= 0:
            return 0
        return total_valor / total_quantidade

    def analisar_carteira(self, investimentos: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analisa uma carteira de investimentos"""
        total_investido = 0
        total_atual = 0
        por_tipo = {}

        for inv in investimentos:
            valor_investido = inv.get("valor_investido", 0)
            quantidade = inv.get("quantidade_cotas", 0)
            preco_atual = inv.get("preco_atual", 0)
            tipo = inv.get("tipo", "OUTROS")

            valor_atual = quantidade * preco_atual
            total_investido += valor_investido
            total_atual += valor_atual

            if tipo not in por_tipo:
                por_tipo[tipo] = {"investido": 0, "atual": 0, "ativos": 0}

            por_tipo[tipo]["investido"] += valor_investido
            por_tipo[tipo]["atual"] += valor_atual
            por_tipo[tipo]["ativos"] += 1

        roi_total = self.calcular_roi(total_investido, total_atual)

        distribuicao = {}
        for tipo, valores in por_tipo.items():
            percentual = (valores["atual"] / total_atual * 100) if total_atual > 0 else 0
            distribuicao[tipo] = {
                **valores,
                "percentual": round(percentual, 2),
                "roi": round(self.calcular_roi(valores["investido"], valores["atual"]), 2)
            }

        return {
            "total_investido": round(total_investido, 2),
            "total_atual": round(total_atual, 2),
            "lucro_prejuizo": round(total_atual - total_investido, 2),
            "roi_total": round(roi_total, 2),
            "distribuicao": distribuicao,
            "total_ativos": len(investimentos),
            "analise_data": datetime.now().isoformat()
        }

    def sugerir_rebalanceamento(self, carteira: Dict[str, Any], alocacao_ideal: Dict[str, float]) -> List[Dict[str, Any]]:
        """Sugere rebalanceamento da carteira"""
        sugestoes = []
        total_atual = carteira.get("total_atual", 0)
        distribuicao = carteira.get("distribuicao", {})

        for tipo, percentual_ideal in alocacao_ideal.items():
            percentual_atual = distribuicao.get(tipo, {}).get("percentual", 0)
            diferenca = percentual_ideal - percentual_atual
            valor_diferenca = (diferenca / 100) * total_atual

            if abs(diferenca) > 2:  # Tolerancia de 2%
                acao = "COMPRAR" if diferenca > 0 else "VENDER"
                sugestoes.append({
                    "tipo": tipo,
                    "acao": acao,
                    "percentual_atual": round(percentual_atual, 2),
                    "percentual_ideal": percentual_ideal,
                    "diferenca_percentual": round(diferenca, 2),
                    "valor_ajuste": round(abs(valor_diferenca), 2)
                })

        return sugestoes

    def _cotacao_mock(self, ticker: str) -> Dict[str, Any]:
        """Retorna cotacao mock para desenvolvimento"""
        cotacoes_mock = {
            "HGLG11": {"preco": 108.50, "nome": "CSHG Logistica FII"},
            "XPLG11": {"preco": 95.20, "nome": "XP Log FII"},
            "ITUB4": {"preco": 32.80, "nome": "Itau Unibanco PN"},
            "VALE3": {"preco": 68.90, "nome": "Vale ON"},
            "PETR4": {"preco": 38.50, "nome": "Petrobras PN"},
            "BBDC4": {"preco": 14.20, "nome": "Bradesco PN"},
        }

        mock = cotacoes_mock.get(ticker.upper(), {"preco": 100, "nome": ticker})

        return {
            "ticker": ticker.upper(),
            "preco": mock["preco"],
            "variacao": 0.5,
            "volume": 1000000,
            "abertura": mock["preco"] * 0.99,
            "maxima": mock["preco"] * 1.02,
            "minima": mock["preco"] * 0.98,
            "fechamento_anterior": mock["preco"] * 0.995,
            "nome": mock["nome"],
            "setor": "Financeiro",
            "updated_at": datetime.now().isoformat()
        }
