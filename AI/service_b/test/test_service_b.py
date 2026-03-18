import unittest
from unittest.mock import MagicMock, patch, AsyncMock
import json
import asyncio
from vllm_client import VLLMClient

class TestServiceB(unittest.IsolatedAsyncioTestCase):
    async def test_spoiler_prompt_construction(self):
        client = VLLMClient()
        plot = "Hero dies."
        messages = ["Who dies?", "The hero dies."]
        
        prompt = client._construct_spoiler_prompt(plot, messages)
        
        self.assertIn("Hero dies.", prompt)
        self.assertIn("The hero dies.", prompt)
        self.assertIn("[Output Format]", prompt)

    async def test_spoiler_parsing_logic(self):
        client = VLLMClient()
        
        # Simulated JSON response from vLLM
        mock_response_content = """
        ```json
        {
            "results": [
                {"index": 0, "is_spoiler": false, "reason": "Question"},
                {"index": 1, "is_spoiler": true, "reason": "Spoiler"}
            ]
        }
        ```
        """
        
        parsed = client._parse_spoiler_response(mock_response_content, 2)
        
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["is_spoiler"], False)
        self.assertEqual(parsed[1]["is_spoiler"], True)
        self.assertEqual(parsed[1]["index"], 1)

    @patch("httpx.AsyncClient.post")
    async def test_check_spoiler_api_call(self, mock_post):
        # Mocking the HTTP response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '{"results": [{"index": 0, "is_spoiler": true, "reason": "Test"}]}'
                }
            }]
        }
        mock_post.return_value = mock_response
        
        client = VLLMClient()
        results = await client.check_spoiler("Plot...", ["Spoiler msg"])
        
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["is_spoiler"])

if __name__ == "__main__":
    unittest.main()
