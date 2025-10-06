#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Agent to help Stock Trading using Google ADK
"""

from vertexai.preview import reasoning_engines
from vertexai.preview.generative_models import GenerativeModel
import vertexai
from typing import Dict, Optional
from datetime import datetime

class StockTraderAgent:
    """
    Stock Trader Agent using Google ADK
    """

    def __init__(self, project_id: str, location: str = "us-central1"):
        """Initialize the agent"""
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel("gemini-2.5-pro")
        self.agent_name = "stock_trader"

    def execute_trade(self, symbol: str, action: str, quantity: int, price: Optional[float] = None) -> Dict:
        """
        Execute a trade

        Args:
            symbol: Stock ticker symbol
            action: Trade action (BUY/SELL/HOLD)
            quantity: Number of shares
            price: Price per share (optional)

        Returns:
            Dictionary with trade execution results
        """

        print(f"[Stock Trader] Executing {action} {quantity} shares of {symbol}")

        # Handle HOLD action
        if action == "HOLD":
            return {
                "trade_id": f"HOLD-{int(datetime.now().timestamp())}",
                "symbol": symbol,
                "action": "HOLD",
                "quantity": 0,
                "price": 0.0,
                "timestamp": datetime.now().isoformat(),
                "risk_assessment": "No trade executed - HOLD recommendation"   
            }
        
        # Validate Action
        if action not in ["BUY", "SELL"]:
            return {
                "error": "Invalid action",
                "valid_actions": ["BUY", "SELL", "HOLD"]
            }
        
        # Use market price if not provided
        current_price = price if price is not None else 150.00

        # Get risk assessment from LLM
        risk_assessment = self.assess_risk(symbol, action, quantity, current_price)

        # Generate trade Id
        trade_id = f"{action}-{symbol}-{int(datetime.now().timestamp())}"

        # Calculate trade value
        total_value = current_price * quantity

        # Execute trade
        trade_result = {
            "trade_id": trade_id,
            "symbol": symbol,
            "action": action,
            "quantity": quantity,
            "price": current_price,
            "status": "EXECUTED",
            "timestamp": datetime.now().isoformat(),
            "risk_accessment": risk_assessment,
            "total_value": total_value,
            "portfolio_impact": {
                "cash_impact": -total_value if action == "BUY" else total_value,
                "position_change": quantity if action == "BUY" else -quantity
            }
        }

        print(f"[StockTrader] Trade executed: {trade_id}")

        return trade_result
    
    def _assess_risk(self, symbol: str, action: str, quantity: int, price: float) -> str:
        """Use LLM to assess trade risk"""

        total_value = price * quantity

        prompt = f"""You are a risk management expert for stock trading. Assess the risk of this trade:

        Symbol: {symbol}
        Action: {action}
        Quantity: {quantity} shares
        Price per Share: ${price}
        Total Trade Value: ${total_value:,.2f}

        Provide a brief risk assessment (2-3 sentences) covering:
        1. Position sizing appropriateness
        2. Market timing considerations
        3. Key risk factors to monitor

        Keep it concise, actionable, and professional.
        """

        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"[StokTrader] Risk assessment failed: {e}")
            return f"Risk assessment unavailable. Proceeding with {action} trade."
        