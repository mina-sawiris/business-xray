"""Errors whose message is safe to show to the model (and, through it, to the user)."""


class ToolError(ValueError):
    """Raised by a tool when the request is invalid. The message is returned to the LLM."""


class ReportingError(RuntimeError):
    """Safe diagnosis for a failed reporting query or connection."""
