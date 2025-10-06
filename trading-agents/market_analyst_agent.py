#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Agent to help Stock Market analysis.
"""

from vertexai.preview import reasoning_engines
from vertexai.preview.generative_models import GenerativeModel
import vertexai
from typing import Dict
import json

class MarketAnalystAgent:
    """
    Market Analyst Agent using Google ADK
    """

    def __init__(self, project_id: str, location: str = "us-central1"):
        """Initialize the agent"""
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel("gemini-2.5-pro")
        self.agent_name = "market_analyst"

    def analyze_stock(self, symbol: str, analysis_type: str = "technical") -> Dict:
        """
        Analyze a stock symbol

        Args:
            symbol: Stock ticker symbol (e.g., "AAPL")
            analysis_type: Type of analysis (technical/fundamental/sentiment)

        Returns:
            Dictionary with analysis results
        """

        print(f"[MarketAnalyst] Analyzing {symbol} ({analysis_type})")

        market_data = self._get_market_data(symbol)

        prompt = f"""You are an expert stock market analyst. Analyze the following stock data and provide a recommendation.

        Stock Symbol: {symbol}
        Analysis Type: {analysis_type}

        Market Data:
        {json.dumps(market_data, indent=2)}

        Based on this data, provide:
        1. Technical analysis of price trends and volume
        2. A clear recommendation: BUY, SELL, or HOLD
        3. Confidence level (0.0 to 1.0)
        4. Key reasoning for your recommendation

        Format your response as JSON with this structure:
        {{
            "analysis": {{
                "price_trend": "bullish/bearish/neutral",
                "volume_analysis": "description",
                "technical_indicators": {{}},
                "key_factors": []
            }},
            "recommendation": "BUY/SELL/HOLD",
            "confidence": 0.85,
            "reasoning": "brief explanation"
        }}
        """

        response = self.model.generate_content(prompt)
        response_text = response.text

        # Extract JSON from response
        if "```json" in response_text:
            json_str = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            json_str = response_text.split("```")[1].split("```")[0].strip()
        else:
            json_str = response_text.strip()

        try:
            result = json.loads(json_str)
        except json.JSONDecodeError:
            result = self._fallback_analysis(symbol, market_data)

        print(f"[MarketAnalyst] Recommendation: {result.get('recommendation')}")

        return result
    
    def _get_market_data(self, symbol: str) -> Dict:
        """Get market data for a symbol"""
        market_data_map = {
            "AAPL": {
                "current_price": 150.00,
                "price_change": "+2.5%",
                "volume": "High",
                "52_week_high": 180.00,
                "52_week_low": 120.00,
                "pe_ratio": 28.5
            },
            "TSLA": {
                "current_price": 210.00,
                "price_change": "-3.2%",
                "volume": "High",
                "52_week_high": 300.00,
                "52_week_low": 150.00,
                "pe_ratio": 65.5
            },
            "GOOGL": {
                "current_price": 140.00,
                "price_change": "+0.3%",
                "volume": "Normal",
                "52_week_high": 155.00,
                "52_week_low": 110.00,
                "pe_ratio": 24.2
            }
        }

        return market_data_map.get(symbol, {
                "current_price": 100.00,
                "price_change": "0.0%",
                "volume": "Normal",
                "52_week_high": 120.00,
                "52_week_low": 110.00,
                "pe_ratio": 24.2
        })

    def _fallback_analysis(self, symbol: str, market_data: dict) -> Dict:
        """Fallback analysis if LLM fails"""
        price_change_str = market_data.get("price_change", "0%").replace("%", "").replace("+", "")
        price_change = float(price_change_str)

        if price_change > 2.0:
            recommendation = "BUY"
            confidence = 0.75
            reasoning = "Strong positive price movement"
        elif price_change < -2.0:
            recommendation = "SELL"
            confidence = 0.70
            reasoning = "Significant negative price movement"
        else:
            recommendation = "HOLD"
            confidence = 0.60
            reasoning = "Neutral market conditions"

        return {
            "analysis": {
                "price_trend": "bullish" if price_change > 0 else "bearish" if price_change < 0 else "neutral",
                "volume_analysis": market_data.get("volume", "Normal"),
                "technical_indicators": market_data,
                "key_factors": ["Price change", "Volume"]
            },
            "recommendation": recommendation,
            "confidence": confidence,
            "reasoning": reasoning
        }
