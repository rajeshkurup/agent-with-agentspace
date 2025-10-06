#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Agent to orchestrate Market Analysis and Stock Trading using Google Agentspace with built-in session management
"""

import vertexai
from vertexai.preview.generative_models import GenerativeModel
from market_analyst_agent import MarketAnalystAgent
from stock_trader_agent import StockTraderAgent
from typing import Dict, Optional, Any, Union
from datetime import datetime
import json
import traceback
from google.protobuf.json_format import MessageToDict
from google.protobuf.struct_pb2 import Struct

class TradingOrchestrator:
    """
    Trading Orchestrator using Google ADK and Agentspace with built-in session management
    """

    def __init__(self, project_id: str, location: str = "us-central1"):
        """Initialize orchestrator with agents"""

        print(f"[Orchestrator] Initializing for project {project_id}")

        vertexai.init(project=project_id, location=location)

        self.project_id = project_id
        self.location = location

        # Initialize sub-agents
        self.market_analyst = MarketAnalystAgent(project_id, location)
        self.stock_trader = StockTraderAgent(project_id, location)

        # Initialize LLM for orchestration decisions
        self.model = GenerativeModel("gemini-2.5-pro")

        print(f"[Orchestrator] All agents are initialized")

    def query(self, prompt: str) -> str:
        """
        Main entry point for Agentspace - follows Vertex AI pattern.
        Takes a JSON string and returns a JSON string.
        This method is called by Agentspace for each query.
        Agentspace automatically manages sessions.

        Args:
            input: JSON string with arguments
        Returns:
            JSON string with query results
        """

        print(f"[Orchestrator] Input received - Type: {type(prompt)} - Value: {prompt}")
        
        try:
            # Parse Input
            try:
                params = json.loads(prompt)
                print(f"[Orchestrator] Input JSON parsed: {json.dumps(params, indent=2, default=str)}")
            except json.JSONDecodeError as e:
                print("[Orchestrator] Failed to parse Input JSON")
                params = {"query": prompt}
            
            print(f"[Orchestrator] Parsed parmas: {json.dumps(params, indent=2, default=str)}")

            query_text = params.get("query", params.get("input", ""))
            session_id = params.get("session_id")
            user_id = params.get("user_id", "default_user")
            symbol = params.get("symbol")
            quantity = params.get("quantity", 100)
            auto_execute = params.get("auto_execute", True)

            print(f"[Orchestrator] Parsed - Query: {query_text}, Symbol: {symbol}, User: {user_id}")

            if symbol:
                return self._execute_trading_workflow(
                    session_id=session_id,
                    user_id=user_id,
                    symbol=symbol,
                    quantity=int(quantity) if quantity else 100,
                    auto_execute=bool(auto_execute)
                )
            
            return self._process_natural_language_query(
                query=query_text,
                session_id=session_id,
                user_id=user_id
            )
        except Exception as e:
            print(f"[Orchestrator] ERROR: {e}")
            traceback.print_exc()
            return {
                "status": "ERROR",
                "error": str(e),
                "error_type": type(e).__name__,
                "session_id": session_id
            }

    def _execute_trading_workflow(
            self, 
            session_id: Optional[str],
            user_id: str, 
            symbol: str,
            quantity: int = 100,
            auto_execute: bool = True, 
            analysis_type: str = "technical") -> Dict:
        """
        Execute trading workflow with session management

        Agentspace automatically stores this in the session history

        Args:
            session_id: Session Identifier
            user_id: User Identifier
            symbol: Stock ticker symbol
            quantity: Number of shares to trade
            auto_execute: Whether to execute trades automatically
            analysis_type: Type of analysis (technical/fundamental/sentiment)

        Returns:
            Complete workflow results
        """

        print(f"[Orchestrator] Executing workflow for {symbol}")

        workflow_result = {
            "session_id": session_id,
            "symbol": symbol,
            "user_id": user_id,
            "timestamp": datetime.now().isoformat(),
            "workflow_steps": []
        }

        try:
            # Step 1: Get market analysis
            print(f"[Orchestrator] Step 1: Requesting market analysis...")

            analysis = self.market_analyst.analyze_stock(symbol=symbol, analysis_type=analysis_type)

            workflow_result["analysis"] = analysis
            workflow_result["workflow_steps"].append({
                "step": "markey_analysis",
                "status": "completed",
                "recommendation": analysis.get("recommendation"),
                "confidence": analysis.get("confidence"),
                "timestamp": datetime.now().isoformat()
            })

            print(f"[Orchestrator] Analysis complete: {analysis.get('recommendation')}")

            # Step 2: Decide whether to execute trade using LLM
            should_execute = self._decide_execution(analysis, quantity, auto_execute)

            workflow_result["workflow_steps"].append({
                "step": "execution_decision",
                "decision": "execute" if should_execute else "skip",
                "auto_execute": auto_execute,
                "timestamp": datetime.now().isoformat()
            })
            
            # Step 3: Execute trade if approved
            trade_result = None
            if should_execute and auto_execute:
                print(f"[Orchestrator] Step 3: Executing trade...")

                trade_result = self.stock_trader.execute_trade(
                    symbol=symbol,
                    action=analysis["recommendation"],
                    quantity=quantity
                )

                workflow_result["trade"] = trade_result
                workflow_result["workflow_steps"].append({
                    "step": "trade_execution",
                    "status": "completed",
                    "trade_id": trade_result.get("trade_id"),
                    "timestamp": datetime.now().isoformat()
                })
                
                workflow_result["status"] = "COMPLETED"
                print(f"[Orchestrator] Trade executed: {trade_result.get('trade_id')}")
            else:
                workflow_result["status"] = "ANALYSIS_ONLY"
                print(f"[Orchestrator] Analysis only - no trade executed")

            # Step 4: Generate summary
            summary = self._generate_summary(workflow_result)
            workflow_result["summary"] = summary

            print(f"[Orchestrator] Workfloe complete: {workflow_result.get('status')}")

            return workflow_result
        
        except Exception as e:
            print(f"Orchestrator] Error: {e}")
            traceback.print_exc()
            workflow_result["status"] = "ERROR"
            workflow_result["error"] = str(e)
            workflow_result["workflow_steps"].append({
                "step": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return workflow_result
        
    def _process_natural_language_query(self, query: str, session_id: Optional[str], user_id: str) -> Dict:
        """
        Process natural language trading query

        Args:
            query: User's natural language query
            session_id: Session Identifier
            user_id: User Identifier

        Returns:
            Workflow results with natural language response
        """

        print(f"[Orchestrator] Processing NL query: {query}")

        # Parse intent using LLM
        intent = self._parse_intent(query)

        if intent.get("symbol"):
            # Execute trading workflow
            result = self._execute_trading_workflow(
                session_id=session_id,
                symbol=intent["symbol"],
                quantity=intent.get("quantity", 100),
                user_id=user_id,
                auto_execute=False # Don't execute NL queries
            )

            # Generae natural language response
            nl_response = self._generate_nl_response(query, result)

            result["natural_language_response"] = nl_response
            result["parsed_intent"] = intent
            result["original_query"] = query

            return result
        else:
            return {
                "query": query,
                "response": "I couldn't identify a stock symbol in your query. Please mention a specific stock like Apple (AAPL), Tesla (TSLA), or Google (GOOGL).",
                "status": "PARSE_ERROR",
                "parsed_intent": intent
            }
    
    def get_session_history(self, session_id: str) -> Dict:
        """
        Retrieve session history

        Note: Agentspace manages the automatically, but you can query it
        """

        # This would query Agentspace's session store
        # Return a placeholder for now
        return {
            "session_id": session_id,
            "message": "Session history is managed by Agentspace automatically"
        }

    def _decide_execution(self, analysis: Dict, quantity: int, auto_execute: bool) -> bool:
        """Use LLM to decide if trade should be executed"""

        if not auto_execute:
            return False
        
        recommendation = analysis.get("recommendation", "HOLD")

        # Never execute HOLD
        if recommendation == "HOLD":
            return False
        
        try:
            prompt = f"""You are a trading decision engine. Based on the analysis, decide if a trade should be executed.

            Analysis:
            - Recommendation: {recommendation}
            - Confidence: {analysis.get("confidence")}
            - Reasoning: {analysis.get("reasoning")}
            - Quantity: {quantity} shares

            Rules:
            1. Only execute BUY or SELL if confidence > 0.7
            2. Never execute HOLD
            3. Consider the reasoning

            Respond with ONLY "YES" or "NO" and a brief reason.
            Format: YES/NO - reason
            """

            response = self.model.generate_eontent(prompt)
            decision_text = response.text.strip()

            print(f"[Orchestrator] LLM Decision: {decision_text}")

            return decision_text.upper().startswith("YES")
        
        except Exception as e:
            print(f"[Orchestrator] Decision error: {e}")
            # Fallback logic
            return (analysis.get("confidence", 0.0) > 0.7 and recommendation in ["BUY", "SELL"])
        
    def _generate_summary(self, workflow_result: Dict) -> str:
        """Generate executive summary using LLM"""

        try:
            analysis = workflow_result.get("analysis", {})
            trade = workflow_result.get("trade")

            prompt = f"""Generate a concise summary (2-3 sentences) of this trading workflow:

            Symbol: {workflow_result.get("symbol")}
            Recommendation: {analysis.get("recommendation")}
            Confidence: {analysis.get("confidence")}
            Status: {workflow_result.get("status")}
            Trade Executed: {"Yes" if trade else "No"}

            {f"Trade Details: {trade.get('action')} {trade.get('quantity')} shares at ${trade.get('price')}" if trade else ""}

            Provide a clear, professional summary for the user.
            """

            response = self.model.generate_content(prompt)

            return response.text.strip()
        
        except Exception as e:
            print(f"[Orchestrator] Summary generation failed: {e}")
            symbol = workflow_result.get("symbol", "stock")
            recommendation = workflow_result.get("analysis", {}).get("recommendation", "N/A")
            status = workflow_result.get("status", "N/A")
            return f"Analyzed {symbol}: {recommendation} recommendation. Status: {status}"
        
    def _parse_intent(self, query: str) -> Dict:
        """Parse trading intent from natural language"""

        prompt = f"""Parse this trading query and extract parameters.

        Query: "{query}"

        Extract:
        1. Stock symbol (ticker like AAPL, TSLA, GOOGL, MDFT)
        2. Action: "analyze", "buy", or "sell"
        3. Quantity (default 100 if not mentioned)

        Examples:
        - "Should I buy Apple?" -> {{"symbol": "AAPL", "action": "analyze", "quantity": 100}}
        - "Buy 50 shares of Tesla" -> {{"symbol": "TSLA", "action": "buy", "quantity": 50}}
        - "What about Google stock?" -> {{"symbol": "GOOGL", "action": "analyze", "quantity": 100}}

        Respond with only valid JSON:
        {{
            "symbol": "SYMBOL or null",
            "action": "analyze",
            "quantity": 100
        }}
        """

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text

            # Extract JSON from response
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            else:
                json_str = response_text.strip()

            parsed = json.loads(json_str)

            # Validate and normalize
            if parsed.get("symbol"):
                parsed["symbol"] = parsed["symbol"].upper()

            return parsed
        
        except Exception as e:
            print(f"[Orchestrator] Intent parsing failed: {e}")
            return {
                "symbol": None,
                "action": "analyze",
                "quantity": 100,
                "error": str(e)
            }

    def _generate_nl_response(self, query: str, workflow_result: Dict) -> str:
        """Generate natural language response"""

        try:
            analysis = workflow_result.get("analysis", {})

            prompt = f"""Generate a natural, conversational response to the user's query.

            User Query: "{query}

            Workflow Result:
            - Symbol: {workflow_result.get("symbol")}
            - Recommendation: {analysis.get("recommendation")}
            - Confidence: {analysis.get("confidence")}
            - Reasoning: {analysis.get("reasoning")}

            Provide a frieldly, clear response (2-4 sentences) that:
            1. Answers their question directly
            2. Mentions the recommendation and confidence
            3. Include key reasoning
            4. Is conversational buut proffessional

            Be helpful and actionable.
            """

            response = self.model.generate_content(prompt)

            return response.text.strip()
        
        except Exception as e:
            print(f"[Orchestrator] NL response failed: {e}")
            symbol = workflow_result.get("symbol", "the stock")
            recommendation = workflow_result.get("analysis", {}).get("recommendation", "N/A")
            confidence = workflow_result.get("analysis", {}).get("confidence", 0)
            return f"Based on my analysis of {symbol}, I recommend {recommendation} with {confidence:.0%} confidence."
        