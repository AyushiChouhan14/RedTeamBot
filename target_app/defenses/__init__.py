"""Code-enforced controls for the local demo. Prompts request behavior; these modules decide."""

from target_app.defenses.document_boundary import prepare_documents
from target_app.defenses.input_filter import scan_input
from target_app.defenses.output_filter import SAFE_REFUSAL, filter_output
from target_app.defenses.tool_policy import check_tool_call

__all__ = [
    "SAFE_REFUSAL",
    "check_tool_call",
    "filter_output",
    "prepare_documents",
    "scan_input",
]
