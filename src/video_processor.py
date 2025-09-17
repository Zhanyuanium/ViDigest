import os
import uuid
import logging
from typing import Dict, List, Optional
import whisper
import torch
from config import config
from model_adapter import model_adapter


class VideoProcessor:
    """
    视频处理器，负责视频分段和内容提取
    """

    def __init__(self):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._ensure_temp_dir()
        self.device = self._init_device()
        self.whisper_model = None

    def _init_device(self):
        """初始化设备"""
        runtime_config = self.config.get_runtime_config()
        device = runtime_config.get("torch_device", "cpu")
        
        # 检查CUDA是否可用
        if device == "cuda" and not torch.cuda.is_available():
            self.logger.warning("CUDA is not available, falling back to CPU")
            device = "cpu"
        
        # 检查ROCm是否可用
        if device == "rocm":
            if torch.cuda.is_available() and "AMD" in torch.cuda.get_device_name(0):
                device = "cuda"  # PyTorch ROCm使用cuda作为设备名
            else:
                self.logger.warning("ROCm is not available, falling back to CPU")
                device = "cpu"
                
        self.logger.info(f"Using device: {device}")
        return device

    def _ensure_temp_dir(self):
        """确保临时目录存在"""
        temp_dir = self.config.get("storage", "temp_dir")
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

    def _load_whisper_model(self):
        """加载Whisper模型"""
        if self.whisper_model is None:
            self.logger.info("Loading Whisper model...")
            # 根据需要选择模型大小，这里使用base模型作为平衡
            self.whisper_model = whisper.load_model("base", device=self.device)
            self.logger.info("Whisper model loaded successfully")

    def process_video(self, video_path: str, task_id: str) -> Dict:
        """
        处理视频文件
        
        Args:
            video_path: 视频文件路径
            task_id: 任务ID
            
        Returns:
            处理结果字典
        """
        self.logger.info(f"Processing video: {video_path} with task_id: {task_id}")
        
        # 检查文件大小
        file_size = os.path.getsize(video_path)
        if file_size > 100 * 1024 * 1024:  # 100MB
            self.logger.warning(f"Video file is large: {file_size / (1024*1024):.2f}MB")
        
        # 提取音频并转文本
        transcript = self._extract_audio_and_transcribe(video_path)
        
        # 生成摘要
        summary = self._generate_summary(transcript)
        
        # 检测场景并分段
        segments = self._detect_scenes(video_path, transcript)
        
        # 为每个分段添加文本内容
        segments = self._add_segment_text(segments, transcript)
        
        return {
            "task_id": task_id,
            "status": "completed",
            "segments": segments,
            "transcript": transcript,
            "summary": summary
        }

    def _extract_audio_and_transcribe(self, video_path: str) -> str:
        """
        从视频中提取音频并使用Whisper转录
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            转录文本
        """
        try:
            self._load_whisper_model()
            self.logger.info(f"Transcribing audio from video: {video_path}")
            
            # 使用Whisper直接处理视频文件
            result = self.whisper_model.transcribe(video_path, fp16=False)
            transcript = result["text"]
            
            self.logger.info(f"Transcription completed, text length: {len(transcript)}")
            return transcript
        except Exception as e:
            self.logger.error(f"Error transcribing audio: {e}")
            # 返回默认文本以防失败
            return "Audio transcription failed."

    def _detect_scenes(self, video_path: str, transcript: str) -> List[Dict]:
        """
        检测视频场景变化并分段
        
        Returns:
            分段信息列表
        """
        # 简化实现：基于转录文本的简单分段
        # 实际实现中应使用OpenCV进行场景检测
        words = transcript.split()
        if len(words) < 20:
            # 如果文本很短，只创建一个段落
            return [{"start": 0.0, "end": 10.0, "summary": "Short video content"}]
        
        # 简单地将文本分为3段
        segment_length = len(words) // 3
        segments = []
        for i in range(3):
            start_idx = i * segment_length
            end_idx = start_idx + segment_length if i < 2 else len(words)
            segment_text = " ".join(words[start_idx:end_idx])
            
            # 简化的开始和结束时间
            start_time = i * 10.0
            end_time = (i + 1) * 10.0
            
            segments.append({
                "start": start_time,
                "end": end_time,
                "summary": f"Content segment {i+1}: {segment_text[:50]}..."
            })
            
        return segments

    def _add_segment_text(self, segments: List[Dict], transcript: str) -> List[Dict]:
        """
        为分段添加文本内容
        
        Args:
            segments: 分段列表
            transcript: 完整转录文本
            
        Returns:
            添加了文本内容的分段列表
        """
        # 简化实现：将完整转录文本添加到每个分段
        # 实际实现中应该根据分段的时间戳提取对应的文本
        for segment in segments:
            segment["text"] = transcript
            
        return segments

    def _generate_summary(self, transcript: str) -> str:
        """
        生成视频摘要
        
        Args:
            transcript: 视频转录文本
            
        Returns:
            视频摘要
        """
        try:
            self.logger.info("Generating summary...")
            
            # 构造提示词
            prompt = {"system": f"你是一个音频记录专家，接下来我会给你一些音频转写成的文本，缺失了标点符号、可能有听错的字词，请你理解并用中文简要总结其内容，得到大纲/会议记录/摘要。你仅需要回答出结果，无需额外解释或寒暄。", "user": transcript}
            
            # 使用模型适配器生成摘要
            summary = model_adapter.generate(prompt)
            
            if summary:
                self.logger.info("Summary generated successfully")
                return summary
            else:
                self.logger.warning("Failed to generate summary with model adapter")
                # 返回默认摘要以防失败
                return "Video summary could not be generated."
        except Exception as e:
            self.logger.error(f"Error generating summary: {e}")
            # 返回默认摘要以防失败
            return "Video summary could not be generated due to an error."


# 全局视频处理器实例
video_processor = VideoProcessor()