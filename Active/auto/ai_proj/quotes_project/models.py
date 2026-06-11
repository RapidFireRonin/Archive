# quotes_project/models.py

from pydantic import BaseModel, Field
from typing import List

class QuoteModel(BaseModel):
    text:   str      = Field(..., description="The text of the quote")
    author: str      = Field(..., description="The author’s full name")
    tags:   List[str]= Field([], description="List of tags for the quote")
