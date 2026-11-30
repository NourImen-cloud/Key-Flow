"""Validation for code documents and automation readiness."""

from dataclasses import dataclass, field

from core.automation_config import AutomationConfig
from core.code_manager import CodeDocument


@dataclass
class ValidationResult:
    """Outcome of validating a document and/or automation configuration."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class CodeValidator:
    """Validates code content and session configuration before automation."""

    def __init__(self, max_size_bytes: int = 2 * 1024 * 1024) -> None:
        self.max_size_bytes = max_size_bytes

    def validate_document(self, document: CodeDocument | None) -> ValidationResult:
        """Ensure a CodeDocument exists, is non-empty, and fits size limits."""
        errors: list[str] = []
        warnings: list[str] = []

        if document is None:
            errors.append("No code document is loaded.")
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

        if not document.content or not document.content.strip():
            errors.append("Code content is empty. Paste or import code before starting.")

        encoded_size = len(document.content.encode("utf-8", errors="replace"))
        if encoded_size > self.max_size_bytes:
            max_mb = self.max_size_bytes / (1024 * 1024)
            errors.append(f"Code exceeds the {max_mb:.1f} MB limit.")

        if "\t" in document.content:
            warnings.append("Document contains tab characters; verify target editor tab settings.")

        return ValidationResult(is_valid=len(errors) == 0, errors=errors, warnings=warnings)

    def validate_session_inputs(
        self,
        document: CodeDocument | None,
        config: AutomationConfig | None,
    ) -> ValidationResult:
        """Validate both document and automation config together."""
        result = self.validate_document(document)
        if config is None:
            result.errors.append("Automation configuration is missing.")
            result.is_valid = False
            return result

        try:
            config.validate()
        except ValueError as exc:
            result.errors.append(str(exc))
            result.is_valid = False

        if config.mode == "keyboard" and document and document.character_count > 10_000:
            result.warnings.append(
                "Large document (>10,000 chars) in keyboard mode; clipboard mode is faster and more reliable."
            )

        return result
