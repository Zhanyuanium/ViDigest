import logging
from typing import Dict, List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from model_adapter import model_adapter


class QASystem:
    """
    问答系统，基于视频内容回答用户问题
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.segments_data = {}  # 存储各任务的分段数据
        self.tfidf_vectorizers = {}  # 存储各任务的TF-IDF向量化器
        self.tfidf_matrices = {}  # 存储各任务的TF-IDF矩阵

    def add_segments_data(self, task_id: str, segments: List[Dict], transcript: str = None):
        """
        添加任务的分段数据，并构建TF-IDF索引
        
        Args:
            task_id: 任务ID
            segments: 分段数据
            transcript: 视频转录文本（可选）
        """
        self.segments_data[task_id] = segments
        
        # 构建TF-IDF索引
        self._build_tfidf_index(task_id, segments, transcript)

    def _build_tfidf_index(self, task_id: str, segments: List[Dict], transcript: str = None):
        """
        为任务构建TF-IDF索引
        
        Args:
            task_id: 任务ID
            segments: 分段数据
            transcript: 视频转录文本（可选）
        """
        # 提取分段文本
        segment_texts = []
        for segment in segments:
            # 优先使用分段的文本，如果没有则使用摘要
            text = segment.get("text", segment.get("summary", ""))
            segment_texts.append(text)
        
        # 如果有完整的转录文本，也添加到索引中
        if transcript:
            segment_texts.append(transcript)
        
        if not segment_texts:
            self.logger.warning(f"No text data available for task {task_id} to build TF-IDF index")
            return
        
        # 创建TF-IDF向量化器
        vectorizer = TfidfVectorizer(
            max_features=1000,  # 限制特征数量
            stop_words=None,    # 不使用停用词，因为可能涉及多种语言
            ngram_range=(1, 2)  # 使用1-gram和2-gram
        )
        
        # 构建TF-IDF矩阵
        try:
            tfidf_matrix = vectorizer.fit_transform(segment_texts)
            self.tfidf_vectorizers[task_id] = vectorizer
            self.tfidf_matrices[task_id] = tfidf_matrix
            self.logger.info(f"TF-IDF index built for task {task_id} with {len(segment_texts)} segments")
        except Exception as e:
            self.logger.error(f"Error building TF-IDF index for task {task_id}: {e}")

    def _search_relevant_segments(self, task_id: str, question: str, top_k: int = 3) -> List[int]:
        """
        使用TF-IDF搜索相关分段
        
        Args:
            task_id: 任务ID
            question: 用户问题
            top_k: 返回最相关的K个分段
            
        Returns:
            相关分段的索引列表
        """
        # 检查是否存在TF-IDF索引
        if task_id not in self.tfidf_vectorizers or task_id not in self.tfidf_matrices:
            self.logger.warning(f"No TF-IDF index found for task {task_id}, returning all segments")
            # 如果没有索引，返回所有分段
            segments = self.segments_data.get(task_id, [])
            return list(range(len(segments)))
        
        try:
            # 向量化问题
            vectorizer = self.tfidf_vectorizers[task_id]
            tfidf_matrix = self.tfidf_matrices[task_id]
            
            question_vector = vectorizer.transform([question])
            
            # 计算余弦相似度
            similarities = cosine_similarity(question_vector, tfidf_matrix).flatten()
            
            # 获取最相似的top_k个分段
            top_indices = np.argsort(similarities)[::-1][:top_k]
            
            # 过滤掉相似度为0的分段
            relevant_indices = [idx for idx in top_indices if similarities[idx] > 0]
            
            self.logger.info(f"Found {len(relevant_indices)} relevant segments for question: {question}")
            return relevant_indices
        except Exception as e:
            self.logger.error(f"Error searching relevant segments for task {task_id}: {e}")
            # 出错时返回所有分段
            segments = self.segments_data.get(task_id, [])
            return list(range(len(segments)))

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
        
        # 使用TF-IDF搜索相关分段
        relevant_indices = self._search_relevant_segments(task_id, question)
        segments = self.segments_data[task_id]
        
        # 获取相关分段
        relevant_segments = [segments[i] for i in relevant_indices if i < len(segments)]
        
        # 构造上下文
        context_parts = []
        for i, idx in enumerate(relevant_indices):
            if idx < len(segments):
                segment = segments[idx]
                text = segment.get("text", segment.get("summary", ""))
                context_parts.append(f"Segment {i+1}: {text}")
        
        context = "\n".join(context_parts)
        
        # 构造提示词
        prompt = f"Based on the following video content segments, please answer the question: {question}\n\nVideo segments:\n{context}"
        
        # 生成回答
        answer = model_adapter.generate(prompt)
        
        return {
            "question": question,
            "answer": answer,
            "source_segments": relevant_indices
        }


# 全局问答系统实例
qa_system = QASystem()