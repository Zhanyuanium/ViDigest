# ViDigest - 视频智能摘要系统

ViDigest是一个智能视频摘要系统，可以从视频中提取内容并生成摘要和时间线。该系统支持多种模型运行方式和设备选择。

## 功能特点

- 视频内容提取与摘要生成
- 支持多种模型运行方式（本地模型、Ollama API、Restful API）
- 支持多种设备（CPU、CUDA、ROCm）
- 视频场景检测与分段
- 基于内容的问答系统

## 安装依赖

```bash
pip install -e .
```

## 配置

系统支持多种配置方式，优先级从高到低为：

1. 命令行参数
2. 环境变量
3. 配置文件 (config.toml)
4. 默认值

### 配置文件示例

```toml
[runtime]
# 设备选择：cpu | cuda | rocm
torch_device = "cpu"

# 模型源：local | ollama | restful
summary_model_source = "local"

[ollama]
host = "http://localhost:11434"
model = "qwen3:4b"

[restful]
endpoint = "http://localhost:8000/v1/completions"
api_key = "your_api_key"

[storage]
# 临时文件目录
temp_dir = "./temp"
# 模型缓存路径
model_cache_dir = "./.cache"
```

## 运行系统

```bash
# 基本启动
python main.py

# 指定设备和模型源
python main.py --torch-device cuda --model-source ollama
```

## API接口

- `POST /upload` - 上传视频文件
- `GET /status/<task_id>` - 获取任务状态
- `GET /summary/<task_id>` - 获取视频摘要
- `POST /ask` - 问答接口
- `GET /config` - 获取当前配置

## 开发规划

详见 [开发规划.md](开发规划.md)
