class InputError(ValueError):
    """The request text is empty or too large to analyse."""


class AIUnavailable(Exception):
    """The LLM provider timed out, refused the call, or kept failing after retries."""


class AIResponseError(Exception):
    """The LLM answered, but not with JSON that matches the expected schema."""
