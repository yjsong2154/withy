from typing import List, Dict, Optional
from pydantic import BaseModel, Field

class ChatMessage(BaseModel):
    id: int
    content: str

class BatchInput(BaseModel):
    party_id: str
    context: str = Field(..., description="Background story or situation")
    messages: List[ChatMessage]

class AnalysisResult(BaseModel):
    is_spoiler: bool
    category: str = Field(..., description="One of: normal, slang, spoiler, fake_spoiler")
    reason: Optional[str] = None

class BatchOutput(BaseModel):
    party_id: str
    results: Dict[str, AnalysisResult] = Field(..., description="Map of MessageID to AnalysisResult")
