import os
import json
import yaml
import requests
from pathlib import Path
from google import genai
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent.parent
MODELS_JSON = ROOT / "config" / "models.json"
PROFILE_YAML = ROOT / "config" / "profiles.yaml"

class ModelManager:
    def __init__(self):
        self.config = json.loads(MODELS_JSON.read_text())
        self.profile = yaml.safe_load(PROFILE_YAML.read_text())

        self.text_model_key = self.profile["llm"]["text_generation"]
        self.model_info = self.config["models"][self.text_model_key]
        self.model_type = self.model_info["type"]

        # ✅ Gemini initialization (your style)
        self.client = None
        if self.model_type == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(api_key=api_key)
                except Exception as e:
                    print(f"Warning: Failed to initialize Gemini client: {e}")
                    print("Falling back to Ollama. Set GEMINI_API_KEY to use Gemini.")
                    # Update to use Ollama model
                    self.text_model_key = "phi4"
                    self.model_info = self.config["models"][self.text_model_key]
                    self.model_type = "ollama"
            else:
                print("Warning: GEMINI_API_KEY not set. Falling back to Ollama.")
                # Update to use Ollama model
                self.text_model_key = "phi4"
                self.model_info = self.config["models"][self.text_model_key]
                self.model_type = "ollama"

    async def generate_text(self, prompt: str) -> str:
        if self.model_type == "gemini":
            return self._gemini_generate(prompt)

        elif self.model_type == "ollama":
            return self._ollama_generate(prompt)

        raise NotImplementedError(f"Unsupported model type: {self.model_type}")

    def _gemini_generate(self, prompt: str) -> str:
        if not self.client:
            raise ValueError("Gemini client not initialized. Set GEMINI_API_KEY environment variable.")
        
        try:
            response = self.client.models.generate_content(
                model=self.model_info["model"],
                contents=prompt
            )

            # ✅ Safely extract response text
            try:
                return response.text.strip()
            except AttributeError:
                try:
                    return response.candidates[0].content.parts[0].text.strip()
                except Exception:
                    return str(response)
        except Exception as e:
            error_str = str(e)
            # Check for rate limit errors
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                print(f"⚠️  Gemini API rate limit exceeded (429). Falling back to Ollama.")
                print("   To use Gemini, wait a few minutes or upgrade your quota.")
                # Switch to Ollama for this request
                if self.model_info.get("type") == "gemini":
                    # Temporarily switch to Ollama
                    original_key = self.text_model_key
                    self.text_model_key = "phi4"
                    self.model_info = self.config["models"][self.text_model_key]
                    try:
                        result = self._ollama_generate(prompt)
                        # Restore original model
                        self.text_model_key = original_key
                        self.model_info = self.config["models"][original_key]
                        return result
                    except Exception as ollama_error:
                        # If Ollama also fails, restore and raise
                        self.text_model_key = original_key
                        self.model_info = self.config["models"][original_key]
                        raise ValueError(f"Both Gemini (rate limited) and Ollama failed: {ollama_error}")
            else:
                print(f"Error generating with Gemini: {e}")
            raise

    def _ollama_generate(self, prompt: str) -> str:
        try:
            response = requests.post(
                self.model_info["url"]["generate"],
                json={"model": self.model_info["model"], "prompt": prompt, "stream": False},
                timeout=30
            )
            response.raise_for_status()
            return response.json()["response"].strip()
        except requests.exceptions.ConnectionError:
            raise ValueError("Ollama is not running. Please start Ollama or set GEMINI_API_KEY to use Gemini.")
        except requests.exceptions.Timeout:
            raise ValueError("Ollama request timed out. Please check if Ollama is running.")
        except Exception as e:
            raise ValueError(f"Ollama error: {str(e)}")
    
    def __del__(self):
        """Cleanup method to properly close the client"""
        if self.client and hasattr(self.client, 'close'):
            try:
                self.client.close()
            except Exception:
                pass  # Ignore errors during cleanup
