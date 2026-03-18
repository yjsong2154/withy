import os
import json
import requests
from typing import List, Dict, Any, Optional
from interfaces import LLMClientInterface

class GMSClient(LLMClientInterface):
    def __init__(self, model_name: str = "gpt-5.2"):
        self.api_key = os.getenv("GMS_KEY")
        
        # Fallback: Load from specific .env location
        if not self.api_key:
            # path: .../training/data/synthetic/.env
            # script is in .../training/data/synthetic/qwen/scripts/gms_client.py
            # So .env is 2 levels up from qwen/scripts -> synthetic/
            script_dir = os.path.dirname(os.path.abspath(__file__))
            env_path = os.path.abspath(os.path.join(script_dir, "../../.env"))
            
            if os.path.exists(env_path):
                try:
                    with open(env_path, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line.startswith("GMS_KEY="):
                                self.api_key = line.split("=", 1)[1].strip('"').strip("'")
                                os.environ["GMS_KEY"] = self.api_key
                                break
                except Exception as e:
                    print(f"Warning: Failed to read .env file at {env_path}: {e}")

        if not self.api_key:
            raise ValueError(f"GMS_KEY not found in env or at {env_path}")
        
        self.base_url = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
        self.model_name = model_name
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

    def generate_json(self, messages: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": 0.7
        }

        try:
            response = requests.post(endpoint, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Clean up potential markdown code blocks
            if content.strip().startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            elif content.strip().startswith("```"):
                content = content.replace("```", "").strip()
            
            return json.loads(content)

        except requests.exceptions.RequestException as e:
            print(f"API Request Failed: {e}")
            if hasattr(response, 'text') and response.text:
                print(f"Error Details: {response.text}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}")
            return None
