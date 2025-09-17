import logging
from typing import Dict, List
from model_adapter import model_adapter


class QASystem:
    """
    问答系统，基于视频内容回答用户问题
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.segments_data = {}  # 存储各任务的分段数据

    def add_segments_data(self, task_id: str, segments: List[Dict]):
        """
        添加任务的分段数据
        
        Args:
            task_id: 任务ID
            segments: 分段数据
        """
        self.segments_data[task_id] = segments

    def answer_question(self, task_id: str, question: str) -> Dict:
        """
        回答用户问题
        
        Args:
            task_id: 任务ID
            question: 用户问题
            
        Returns:
            回答结果
        """
        self.logger.info(f"Answering question for task {task_id}: {question}")
        
        # 检查任务是否存在
        if task_id not in self.segments_data:
            return {
                "error": f"Task {task_id} not found"
            }
        
        # 检索相关分段（这里简化为返回所有分段）
        relevant_segments = self.segments_data[task_id]
        
        # 构造上下文
        context = "\n".join([seg.get("summary", "") for seg in relevant_segments])
        
        # 构造提示词
        prompt = f"Based on the following video content segments, please answer the question: {question}\n\nVideo segments:\n{context}"
        
        # 生成回答
        answer = model_adapter.generate(prompt)
        
        return {
            "question": question,
            "answer": answer,
            "source_segments": list(range(len(relevant_segments)))  # 简化为所有分段索引
        }


# 全局问答系统实例
qa_system = QASystem()