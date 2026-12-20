"""The contract between the LLM and the rest of the system.

The model never posts free text to GitHub. It must return JSON that matches
these models exactly; anything else is rejected before a developer sees it.
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


SEVERITY_RANK = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}


class Category(str, Enum):
    BUG = "bug"
    SECURITY = "security"
    TESTING = "testing"
    PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"


class Finding(BaseModel):
    # extra="forbid": unexpected keys from the model are an error, not ignored.
    model_config = ConfigDict(extra="forbid")

    file: str = Field(min_length=1, max_length=300)
    line: int = Field(ge=1)
    severity: Severity
    category: Category
    title: str = Field(min_length=3, max_length=120)
    explanation: str = Field(min_length=3, max_length=800)
    suggestion: str = Field(default="", max_length=800)


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=1000)
    findings: list[Finding] = Field(default_factory=list, max_length=25)
