import toml
import os
import argparse
from typing import Dict, Any


class Config:
    def __init__(self):
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        # 默认配置
        default_config = {
            "runtime": {
                "torch_device": "cpu",
                "summary_model_source": "ollama"
            },
            "ollama": {
                "host": "http://localhost:11434",
                "model": "qwen:8b"
            },
            "restful": {
                "endpoint": "http://localhost:8000/v1/completions",
                "api_key": "your_api_key",
                "model": "your_model"
            },
            "storage": {
                "temp_dir": "./temp",
                "model_cache_dir": "./.cache"
            }
        }

        # 加载配置文件
        config_file = "config.toml"
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                file_config = toml.load(f)
                self._merge_dict(default_config, file_config)

        # 环境变量覆盖
        self._load_from_env(default_config)

        # 命令行参数覆盖
        self._load_from_args(default_config)

        return default_config

    def _merge_dict(self, base: Dict, update: Dict) -> None:
        """合并字典"""
        for key, value in update.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                self._merge_dict(base[key], value)
            else:
                base[key] = value

    def _load_from_env(self, config: Dict[str, Any]) -> None:
        """从环境变量加载配置"""
        env_mapping = {
            "TORCH_DEVICE": ("runtime", "torch_device"),
            "SUMMARY_MODEL_SOURCE": ("runtime", "summary_model_source"),
            "OLLAMA_HOST": ("ollama", "host"),
            "OLLAMA_MODEL": ("ollama", "model"),
            "RESTFUL_ENDPOINT": ("restful", "endpoint"),
            "RESTFUL_API_KEY": ("restful", "api_key"),
        }

        for env_var, (section, key) in env_mapping.items():
            value = os.getenv(env_var)
            if value is not None:
                config[section][key] = value

    def _load_from_args(self, config: Dict[str, Any]) -> None:
        """从命令行参数加载配置"""
        parser = argparse.ArgumentParser()
        parser.add_argument("--torch-device", choices=["cpu", "cuda", "rocm"])
        parser.add_argument("--model-source", choices=["local", "ollama", "restful"])
        parser.add_argument("--ollama-model")

        args = parser.parse_args()

        if args.torch_device:
            config["runtime"]["torch_device"] = args.torch_device

        if args.model_source:
            config["runtime"]["summary_model_source"] = args.model_source

        if args.ollama_model:
            config["ollama"]["model"] = args.ollama_model

    def get(self, *keys):
        """获取配置值"""
        value = self.config
        for key in keys:
            value = value.get(key, {})
        return value if value != {} else None

    def get_runtime_config(self):
        """获取运行时配置"""
        return self.config.get("runtime", {})

    def get_ollama_config(self):
        """获取Ollama配置"""
        return self.config.get("ollama", {})

    def get_restful_config(self):
        """获取Restful配置"""
        return self.config.get("restful", {})

    def get_storage_config(self):
        """获取存储配置"""
        return self.config.get("storage", {})


# 全局配置实例
config = Config()