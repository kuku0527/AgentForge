"""长期记忆

基于向量相似度检索的长期记忆实现。
使用简单的向量化方法（TF-IDF风格）进行语义检索。
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
from collections import Counter
from pathlib import Path

from agentforge.core.message import Message
from agentforge.memory.base import Memory

logger = logging.getLogger(__name__)


class LongTermMemory(Memory):
    """
    长期记忆：基于向量相似度检索。

    使用简化的TF-IDF向量化方法计算消息间的语义相似度，
    支持持久化存储到文件系统。

    适用场景：
    - 需要长期保存历史对话
    - 需要按语义相似度检索相关记忆
    - 需要持久化的记忆存储

    Attributes:
        storage_path: 持久化存储路径
        max_entries: 最大条目数
    """

    def __init__(self, storage_path: str | None = None, max_entries: int = 10000) -> None:
        self._messages: list[Message] = []
        self._vectors: list[dict[str, float]] = []
        self._idf: dict[str, float] = {}
        self.storage_path = storage_path
        self.max_entries = max_entries

        # 尝试从文件加载
        if storage_path and os.path.exists(storage_path):
            self._load()

    def add(self, message: Message) -> None:
        """添加消息并计算其向量表示"""
        if len(self._messages) >= self.max_entries:
            # 淘汰最旧的
            self._messages.pop(0)
            self._vectors.pop(0)

        self._messages.append(message)
        text = str(message.content)
        vector = self._compute_tfidf_vector(text)
        self._vectors.append(vector)

        # 定期更新IDF
        if len(self._messages) % 10 == 0:
            self._update_idf()

        logger.debug(f"长期记忆添加消息，当前{len(self._messages)}条")

    def retrieve(self, query: str | None = None, limit: int = 10) -> list[Message]:
        """
        检索记忆。

        如果提供query，使用余弦相似度检索最相关的消息。
        否则按时间顺序返回。

        Args:
            query: 检索查询文本
            limit: 返回数量

        Returns:
            相关消息列表
        """
        if not query or not self._messages:
            return self._messages[-limit:]

        query_vector = self._compute_tfidf_vector(query)
        similarities = []

        for i, doc_vector in enumerate(self._vectors):
            sim = self._cosine_similarity(query_vector, doc_vector)
            similarities.append((sim, i))

        # 按相似度降序排列
        similarities.sort(reverse=True)
        return [self._messages[idx] for _, idx in similarities[:limit]]

    def clear(self) -> None:
        """清空记忆"""
        self._messages.clear()
        self._vectors.clear()
        self._idf.clear()

    def size(self) -> int:
        """当前消息数量"""
        return len(self._messages)

    def _tokenize(self, text: str) -> list[str]:
        """简单的分词器，支持中英文"""
        # 转小写，移除标点
        text = text.lower()
        text = re.sub(r'[^\w\s一-鿿]', ' ', text)

        tokens = []
        # 英文按空格分词
        english_tokens = text.split()
        for token in english_tokens:
            if token.isascii() and len(token) > 1:
                tokens.append(token)
            # 中文按字分词
            for char in token:
                if '一' <= char <= '鿿':
                    tokens.append(char)

        return tokens

    def _compute_tf(self, tokens: list[str]) -> dict[str, float]:
        """计算词频"""
        counter = Counter(tokens)
        total = len(tokens)
        if total == 0:
            return {}
        return {term: count / total for term, count in counter.items()}

    def _update_idf(self) -> None:
        """更新逆文档频率"""
        n_docs = len(self._messages)
        if n_docs == 0:
            return

        doc_freq: dict[str, int] = {}
        for msg in self._messages:
            tokens = set(self._tokenize(str(msg.content)))
            for token in tokens:
                doc_freq[token] = doc_freq.get(token, 0) + 1

        self._idf = {
            term: math.log(n_docs / (1 + freq))
            for term, freq in doc_freq.items()
        }

    def _compute_tfidf_vector(self, text: str) -> dict[str, float]:
        """计算TF-IDF向量"""
        tokens = self._tokenize(text)
        tf = self._compute_tf(tokens)

        if not self._idf:
            # 如果还没有IDF，使用简单的TF
            return tf

        return {
            term: tf_val * self._idf.get(term, 1.0)
            for term, tf_val in tf.items()
        }

    def _cosine_similarity(self, vec1: dict[str, float], vec2: dict[str, float]) -> float:
        """计算两个向量的余弦相似度"""
        # 获取共同键
        common_keys = set(vec1.keys()) & set(vec2.keys())
        if not common_keys:
            return 0.0

        dot_product = sum(vec1[k] * vec2[k] for k in common_keys)
        norm1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        norm2 = math.sqrt(sum(v ** 2 for v in vec2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def save(self) -> None:
        """持久化存储到文件"""
        if not self.storage_path:
            return

        path = Path(self.storage_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "messages": [
                {
                    "id": m.id,
                    "type": m.type.value,
                    "sender": m.sender,
                    "receiver": m.receiver,
                    "content": str(m.content),
                    "timestamp": m.timestamp.isoformat(),
                }
                for m in self._messages
            ]
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"长期记忆已保存到 {self.storage_path}")

    def _load(self) -> None:
        """从文件加载"""
        if not self.storage_path:
            return

        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            from agentforge.core.message import MessageType
            for item in data.get("messages", []):
                msg = Message(
                    id=item["id"],
                    type=MessageType(item["type"]),
                    sender=item["sender"],
                    receiver=item.get("receiver"),
                    content=item["content"],
                )
                self._messages.append(msg)
                vector = self._compute_tfidf_vector(str(msg.content))
                self._vectors.append(vector)

            self._update_idf()
            logger.info(f"从 {self.storage_path} 加载了 {len(self._messages)} 条记忆")
        except Exception as e:
            logger.error(f"加载长期记忆失败: {e}")
