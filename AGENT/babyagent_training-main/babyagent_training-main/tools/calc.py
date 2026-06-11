def calculator(expression: str) -> str:
    """
    Evaluate a simple math expression.

    Example:
        calculator("2 + 2 * 5")

    Returns:
        Result of the calculation as a string.
    """
    try:
        # very basic safe eval (no builtins)
        result = eval(expression, {"__builtins__": {}})
        return f"🧮 Result: {result}"
    except Exception as e:
        return f"❌ Error: {e}"