import requests
import logging
from config import config
from typing import Optional


class ModelAdapter:
    """
    模型适配器，支持本地模型、Ollama API和Restful API
    """

    def __init__(self):
        self.config = config
        self.logger = logging.getLogger(__name__)

    def generate(self, prompt: dict) -> Optional[str]:
        """
        生成文本摘要或回答
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            生成的文本，如果失败返回None
        """
        model_source = self.config.get("runtime", "summary_model_source")
        
        try:
            if model_source == "local":
                return self._local_inference()
            elif model_source == "ollama":
                return self._ollama_inference(prompt)
            elif model_source == "restful":
                return self._restful_inference(prompt)
            else:
                self.logger.error(f"Unsupported model source: {model_source}")
                return None
        except Exception as e:
            self.logger.error(f"Error during model inference: {e}")
            return None

    def _local_inference(self, prompt: dict) -> str:
        """
        本地模型推理（占位实现）
        """
        self.logger.info("Using local model for inference")
        # 这里应该是实际的本地模型调用逻辑
        # 由于是占位实现，我们返回模拟结果
        return f"Local model response for prompt: {prompt}"

    def _ollama_inference(self, prompt: dict) -> str:
        """
        Ollama API推理
        """
        self.logger.info("Using Ollama API for inference")
        ollama_config = self.config.get_ollama_config()
        host = ollama_config.get("host", "http://localhost:11434")
        model = ollama_config.get("model", "qwen3:8b")
        
        url = f"{host}/api/generate"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ],
            "stream": False
        }
        
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            self.logger.error(f"Ollama API error: {response.status_code} - {response.text}")
            return ""

    def _restful_inference(self, prompt: dict) -> str:
        """
        Restful API推理
        """
        self.logger.info("Using Restful API for inference")
        restful_config = self.config.get_restful_config()
        endpoint = restful_config.get("endpoint")
        api_key = restful_config.get("api_key")
        model = restful_config.get("model")
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ],
            "stream": False
        }
        response = requests.post(endpoint, json=payload, headers=headers)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"].replace("%n", "\n")
        else:
            self.logger.error(f"Restful API error: {response.status_code} - {response.text}")
            return ""


# 全局模型适配器实例
model_adapter = ModelAdapter()