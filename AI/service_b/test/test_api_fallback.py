
import sys
import os
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Add src to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(current_dir, '..', 'src')
sys.path.append(src_path)

from fastapi.testclient import TestClient
from main import app, spring_client, sasrec_service, vllm

# Mock external services to avoid heavy loading and network calls
@pytest.fixture
def client():
    # 1. Mock SASRecService
    sasrec_service.load_resources = MagicMock(return_value=None)
    sasrec_service.is_loaded = MagicMock(return_value=True)
    sasrec_service.recommend = MagicMock(return_value=[101, 102, 103]) # Dummy recs
    sasrec_service.movie_metadata = {101: {"title": "Test Movie 1"}, 102: {"title": "Test Movie 2"}, 103: {"title": "Test Movie 3"}}
    
    # 2. Mock vLLM
    vllm.is_healthy = AsyncMock(return_value=True)
    
    # 3. Mock Spring Client (Default behavior: Fail)
    # We will override this in specific tests if needed
    spring_client.get_watch_history = AsyncMock(side_effect=Exception("Connection Failed"))
    
    with TestClient(app) as test_client:
        yield test_client

def test_recommend_fallback_on_spring_failure(client):
    """
    Scenario: Spring Server is down or returns 401.
    Expected: API should catch the exception, log it, and return Cold Start recommendations.
    """
    
    # Ensure SpringClient fails
    spring_client.get_watch_history = AsyncMock(side_effect=Exception("Simulated Network Error"))
    
    payload = {
        "user_id": 999,
        "onboarding_genres": ["Action", "Comedy"],
        "active_party_movies": [],
        "top_k": 5
    }
    
    response = client.post("/api/v1/recommend", json=payload)
    
    # Check Status Code
    assert response.status_code == 200, f"Expected 200, got {response.status_code}. Details: {response.text}"
    
    # Check Response Body
    data = response.json()
    assert "recommendations" in data
    assert data["recommendations"] == [101, 102, 103] # Should match mocked sasrec return
    
    print("\n✅ API Fallback Test Passed: returned recommendations despite Spring failure.")

def test_recommend_success_with_history(client):
    """
    Scenario: Spring Server returns valid history.
    Expected: API should use that history for recommendation.
    """
    
    # Mock successful Spring response
    spring_client.get_watch_history = AsyncMock(return_value=[500, 600])
    
    # Mock SASRec to behave differently if history is present (logic inside mock can be simple)
    # Here we just verify spring_client was called correctly
    
    payload = {
        "user_id": 123,
        "onboarding_genres": ["Drama"],
        "active_party_movies": [],
        "top_k": 5
    }
    
    response = client.post("/api/v1/recommend", json=payload)
    
    assert response.status_code == 200
    
    # Verify Spring Client was called with correct user_id
    spring_client.get_watch_history.assert_called_with(user_id=123)
    print("\n✅ API Success Test Passed: Spring Client called with user_id.")
