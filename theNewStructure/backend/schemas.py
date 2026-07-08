from pydantic import BaseModel
from typing import List, Optional

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    article_id: str
    message: str
    history: Optional[List[ChatMessage]] = []