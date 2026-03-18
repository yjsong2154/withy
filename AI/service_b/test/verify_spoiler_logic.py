import asyncio
import sys
import os
from unittest.mock import MagicMock, patch

# Add src to path with PRIORITY
sys.path.insert(0, os.path.join(os.getcwd(), "service_b", "src"))

from vllm_client import VLLMClient
import vllm_client
import logging

# Configure Logging
logging.basicConfig(level=logging.DEBUG)

print(f"DEBUG: vllm_client file: {vllm_client.__file__}")

async def test_spoiler_logic():

    print("🧪 Testing Individual Spoiler Check Logic...")
    
    client = VLLMClient()
    
    # Mock Data
    movie_plot = "Hero dies at the end."
    messages = [
        "The hero dies!", # Spoiler
        "Hello everyone." # Safe
    ]
    
    # Define Mock Responses
    # We expect 2 calls.
    mock_responses = [
        # Response for msg 0
        {
            "choices": [{
                "message": {
                    "content": '{"classification": "SPOILER", "reason": "Contains death spoiler"}'
                }
            }]
        },
        # Response for msg 1
        {
            "choices": [{
                "message": {
                    "content": '{"classification": "SAFE", "reason": "Greeting"}'
                }
            }]
        }
    ]
    
    # Mock httpx.AsyncClient
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_instance = mock_client_cls.return_value
        mock_instance.__aenter__.return_value = mock_instance
        
        # Configure side_effect for post to return different values
        async def side_effect(*args, **kwargs):
            # Inspect payload to return correct response
            json_body = kwargs.get("json", {})
            user_content = json_body["messages"][1]["content"]
            
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            
            if "The hero dies!" in user_content:
                mock_resp.json.return_value = mock_responses[0]
            else:
                mock_resp.json.return_value = mock_responses[1]
                
            return mock_resp
            
        mock_instance.post.side_effect = side_effect
        
        # Run Code
        results = await client.check_spoiler(movie_plot, messages)
        
        # Verify
        print(results)
        
        assert len(results) == 2
        
        # Msg 0 -> Spoiler
        assert results[0]['index'] == 0
        assert results[0]['is_spoiler'] == True
        assert results[0]['reason'] == "Contains death spoiler"
        
        # Msg 1 -> Safe
        assert results[1]['index'] == 1
        assert results[1]['is_spoiler'] == False
        assert results[1]['reason'] == "Greeting"
        
        print("✅ Verification Passed! Individual checks working correctly.")

if __name__ == "__main__":
    asyncio.run(test_spoiler_logic())
