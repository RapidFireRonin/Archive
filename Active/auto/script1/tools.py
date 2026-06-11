# tools.py
from pydantic import BaseModel, Field
from smolagents.tools import Tool
import json

# --- MySimpleTool Definition ---
class MySimpleTool(Tool):
    name: str = "my_simple_tool"
    description: str = "A simple custom tool that returns a fixed string message."
    inputs: dict = {}
    output_type: str = "string"

    def forward(self) -> str:
        final_output_string = "MySimpleTool was called successfully!"
        print(f"[{self.name} LOG] Executing and returning: '{final_output_string}'")
        return final_output_string

# --- TextAnalyserTool Definition ---
class TextAnalysisResult(BaseModel): # Pydantic model for internal structure
    length: int
    word_count: int
    keyword_found: bool
    analysed_text_snippet: str

class TextAnalyserTool(Tool):
    name: str = "text_analyser"
    description: str = (
        "Analyses a given text string. It returns a JSON string "
        "containing the text's length, word count, whether the keyword 'agent' was found, "
        "and a snippet of the analysed text."
    )
    inputs: dict = {
        "text_to_analyse": {
            "type": "string",
            "description": "The text string that needs to be analysed."
        }
    }
    output_type: str = "string"

    def forward(self, text_to_analyse: str) -> str:
        print(f"[{self.name} LOG] Received text for analysis: '{text_to_analyse[:50]}...'")

        if not isinstance(text_to_analyse, str):
            raise ValueError("text_to_analyse must be a string.")
        length = len(text_to_analyse)
        words = text_to_analyse.split()
        word_count = len(words)
        keyword = "agent"
        keyword_found = keyword.lower() in text_to_analyse.lower()
        snippet = text_to_analyse[:30] + "..." if len(text_to_analyse) > 30 else text_to_analyse

        analysis_data = TextAnalysisResult(
            length=length,
            word_count=word_count,
            keyword_found=keyword_found,
            analysed_text_snippet=snippet
        )
        output_json_string = analysis_data.model_dump_json()

        print(f"[{self.name} LOG] Returning analysis: {output_json_string}")
        return output_json_string