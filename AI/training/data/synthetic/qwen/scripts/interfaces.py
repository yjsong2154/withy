from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class LLMClientInterface(ABC):
    """Abstract interface for LLM clients."""
    @abstractmethod
    def generate_json(self, messages: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
        """
        Generates a JSON response from the LLM based on the provided messages.
        
        Args:
            messages: A list of message dictionaries (role, content).
            
        Returns:
            Parsed JSON dictionary or None if generation failed.
        """
        pass

class DataGeneratorInterface(ABC):
    """Abstract interface for Data Generators."""
    @abstractmethod
    def create_batch(self, target_context: Any) -> Optional[Dict[str, Any]]:
        """
        Creates a batch of data based on the given context.
        
        Args:
            target_context: Context data (e.g., movie title/plot, or a blueprint object).
            
        Returns:
            Generated data batch as a dictionary.
        """
        pass
