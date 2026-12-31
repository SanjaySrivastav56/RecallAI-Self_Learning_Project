import logging

logger = logging.getLogger(__name__)


class MemoryManager:
    def __init__(self, config):
        self.available = False
        try:
            from mem0 import Memory

            self.memory = Memory.from_config(config)
            self.available = True
        except Exception as e:
            logger.error("Failed to initialize Mem0: %s", e)
            self.memory = None
            self.init_error = str(e)

    def add_memory(self, messages, user_id, infer=True):
        if not self.available:
            return None
        try:
            return self.memory.add(messages, user_id=user_id, infer=infer)
        except Exception as e:
            logger.error("Failed to add memory: %s", e)
            return None

    def search_memories(self, query, user_id, limit=5):
        if not self.available:
            return []
        try:
            results = self.memory.search(query, filters={"user_id": user_id}, top_k=limit)
            return self._normalize_results(results)
        except Exception as e:
            logger.error("Failed to search memories: %s", e)
            return []

    def get_all_memories(self, user_id):
        if not self.available:
            return []
        try:
            results = self.memory.get_all(filters={"user_id": user_id}, top_k=1000)
            return self._normalize_results(results)
        except Exception as e:
            logger.error("Failed to get all memories: %s", e)
            return []

    def update_memory(self, memory_id, data):
        if not self.available:
            return None
        try:
            return self.memory.update(memory_id=memory_id, data=data)
        except Exception as e:
            logger.error("Failed to update memory: %s", e)
            return None

    def delete_memory(self, memory_id):
        if not self.available:
            return False
        try:
            self.memory.delete(memory_id=memory_id)
            return True
        except Exception as e:
            logger.error("Failed to delete memory: %s", e)
            return False

    def delete_all_memories(self, user_id):
        if not self.available:
            return False
        try:
            self.memory.delete_all(user_id=user_id)
            return True
        except Exception as e:
            logger.error("Failed to delete all memories: %s", e)
            return False

    def get_memory_history(self, memory_id):
        if not self.available:
            return []
        try:
            return self.memory.history(memory_id=memory_id)
        except Exception as e:
            logger.error("Failed to get memory history: %s", e)
            return []

    @staticmethod
    def _normalize_results(results):
        if isinstance(results, dict) and "results" in results:
            return results["results"]
        if isinstance(results, list):
            return results
        return []
