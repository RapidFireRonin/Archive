from pydantic import BaseModel, Field
import json

# Note: No @tool decorator from pydantic_ai.tool is used here.
# These are plain functions that pydantic-ai will process.



def my_simple_tool() -> str:
    """
    A simple custom tool that returns a fixed string message.
    Call this tool if the user asks for a simple, predefined action or message.
    """
    final_output_string = "MySimpleTool was called successfully!"
    print(f"[my_simple_tool LOG] Executing and returning: '{final_output_string}'")
    return final_output_string

class TextAnalysisResult(BaseModel):
    """Output model for text analysis results."""
    length: int
    word_count: int
    keyword_found: bool
    analysed_text_snippet: str

class TextAnalyserInput(BaseModel):
    """Input model for the text_analyser tool."""
    text_to_analyse: str = Field(description="The text string that needs to be analysed.")

def text_analyser(inputs: TextAnalyserInput) -> str:
    """
    Analyses a given text string. It returns a JSON string containing the text's length,
    word count, whether the keyword 'agent' was found, and a snippet of the analysed text.
    Use this tool when detailed analysis of a piece of text is required.
    """
    text_to_analyse = inputs.text_to_analyse
    print(f"[text_analyser LOG] Received text for analysis: '{text_to_analyse[:50]}...'")

    if not isinstance(text_to_analyse, str):
        error_msg = "Input 'text_to_analyse' must be a string."
        print(f"[text_analyser LOG] Error: {error_msg}")
        # According to PydanticAI docs, returning a string representation of the error is one way.
        # Raising ModelRetry or letting Pydantic validation handle it (if args were directly from LLM) are others.
        return json.dumps({"error": error_msg, "message": "Tool execution failed due to invalid input type."})

    length = len(text_to_analyse)
    words = text_to_analyse.split()
    word_count = len(words)
    keyword = "agent" # The keyword to search for
    keyword_found = keyword.lower() in text_to_analyse.lower()
    snippet = text_to_analyse[:30] + "..." if len(text_to_analyse) > 30 else text_to_analyse

    analysis_data = TextAnalysisResult(
        length=length,
        word_count=word_count,
        keyword_found=keyword_found,
        analysed_text_snippet=snippet
    )
    output_json_string = analysis_data.model_dump_json()

    print(f"[{text_analyser.__name__} LOG] Returning analysis: {output_json_string}")
    return output_json_string