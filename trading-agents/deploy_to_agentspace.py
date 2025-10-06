#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deploy Google ADK agent into Agentspace.
"""

from vertexai.preview import reasoning_engines
import vertexai
from trading_orchestrator_adk import TradingOrchestrator
import sys
import traceback

def deploy_trading_orchestrator(
        project_id: str, 
        location: str = "us-central1", 
        display_name: str = "trading-orchestrator",
        staging_bucket: str = None):
    """
    Deploy Trading Orchestrator to Agentspace with built-in session management

    Args:
        project_id: GCP project Id
        location: GCP region
        display_name: Agent Name
    """

    if not staging_bucket:
        staging_bucket = f"gs://{project_id}-vertex-ai-staging"

    print(f"Deploying to Agentspace...")
    print(f"Project: {project_id}")
    print(f"Location: {location}")
    print(f"Staging Bucket: {staging_bucket}")
    print(f"Display Name: {display_name}")
    print("")

    # Initialize Vertex AI
    vertexai.init(project=project_id, location=location, staging_bucket=staging_bucket)

    # Create orchestrator instance
    print("Creating orchestrator instance...")
    orchestrator = TradingOrchestrator(project_id=project_id, location=location)

    print("Deploying to Vertex AI Reasoning Engine with Agentspace...")

    try:
        # Deploy to Reasoning Engine
        # Agentspace session management is automatically enabled
        remote_agent = reasoning_engines.ReasoningEngine.create(
            orchestrator,
            requirements=[
                "google-cloud-aiplatform>=1.38.0",
                "vertexai>=1.38.0"
            ],
            display_name=display_name,
            description="Multi-agent trading system with Agentspace session management",
            # Agentspace configuration
            extra_packages=[
                "./market_analyst_agent.py",
                "./stock_trader_agent.py",
                "./trading_orchestrator_adk.py"
            ]
        )

        print("\n" + "="*60)
        print("Deployment Successful")
        print("="*60)
        print(f"Resource Name: {remote_agent.resource_name}")
        print(f"Display Name: {display_name}")
        print("")
        print("Agentspace Features Enabled:")
        print("Built-in session management")
        print("Automatic conversation history")
        print("Persistent state across calls")
        print("Multi-Agent coordination")
        print("")
        print("Usage:")
        print(" 1. Use Vertex AI SDK to query the agent")
        print(" 2. Sessions are automatically created and managed")
        print(" 3. Conversation history is persisted")
        print("")

        return remote_agent
    
    except Exception as e:
        print(f"\n Deployment failed: {e}")
        traceback.print_exc()
        raise

def test_deployed_agent(agent):
    """Test the deployed agent with session management"""

    print("\n" + "="*60)
    print("Testing Deployed Agent with Sessions")
    print("="*60)

    # Test 1: First query (creates new session)
    print("\nTest 1: Initial Query (New Session)")
    print("-"*60)

    response1 = agent.query(prompt='{"query":"Should I buy Apple Stock?", "user_id": "test_user_1", "session_id": "test_session_001"}')

    print(f"Response: {response1}")
    session_id = response1.get("session_id")
    print(f"\n Session created: {session_id}")

    # Test 2: Continue in same session
    print("-"*60)

    response2 = agent.query(prompt='{"query":"What about Tesla?", "user_id": "test_user_1", "session_id": "test_session_001"}')

    print(f"Response: {response2}")
    print(f"\n Session continued: {response2.get('session_id')}")

    # Test 3: Direct API call with parameters
    print("\n\n Test 3: Direct Trading Workflow")
    print("-"*60)

    response3 = agent.query(prompt='{"query":"execute_trading_workflow", "user_id": "test_user_1", "session_id": "test_session_001", "symbol": "GOOGL", "quantity": 50, "auto_execute": true}')

    print(f"Response: {response3}")
    print(f" Workflow executed in session: {response3.get('session_id')}")

    print("\n" + "="*60)
    print("All tests are completed!")
    print("="*60)
    print("\n Agentspace is automatically managing:")
    print(" * Session creation")
    print(" * Conversation history")
    print(" * State persistence")
    print(" * Multi-turn context")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python deploy_to_agentspace.py PROJECT_ID [LOCATION]")
        sys.exit(1)
    
    project_id = sys.argv[1]
    location = sys.argv[2] if len(sys.argv) > 2 else "us-central1"

    agent = deploy_trading_orchestrator(project_id, location)

    if agent:
        test_deployed_agent(agent)

        print("\n" + "="*60)
        print("Deployment Complete!")
        print("\n" + "="*60)
        print(f"\nAgent Resource: {agent.resource_name}")
        print("\nNext Steps:")
        print(" 1. Query the agent via Vertex AI SDK")
        print(" 2. Sessions are managed automatically")
        print(" 3. View session history in Vertex AI Console")
