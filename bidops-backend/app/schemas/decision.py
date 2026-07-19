"""Pydantic schemas for Decision Intelligence — Compliance Matrix, Recommendation, Gap Analysis."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    ComplianceMatrixVerificationStatus,
    MatchStatus,
    RecommendationType,
    RequirementType,
    RiskLevel,
)


class ComplianceMatrixEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    requirement_id: uuid.UUID
    status: MatchStatus
    supporting_evidence: str | None
    notes: str | None
    requires_verification: bool
    verification_reason: str | None
    risk_level: RiskLevel | None
    verification_status: ComplianceMatrixVerificationStatus
    matching_confidence: float | None
    evidence_reference: uuid.UUID | None


class RecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mission_id: uuid.UUID
    recommendation_type: RecommendationType
    executive_summary: str | None
    risk_level: RiskLevel | None
    generated_at: datetime
    document_confidence: float | None
    entity_confidence: float | None
    matching_confidence: float | None
    recommendation_confidence: float | None
    overall_confidence: float | None
    snapshot_id: uuid.UUID | None


class GapAnalysisEntry(BaseModel):
    """Computed at response time from the Compliance Matrix, not a stored table — same
    principle as M4's freshness: derived data, not a new persistence concept."""

    requirement_id: uuid.UUID
    requirement_type: RequirementType
    description: str | None
    mandatory: bool
    status: MatchStatus
    reason: str | None


class EvaluationResponse(BaseModel):
    recommendation: RecommendationRead
    compliance_matrix: list[ComplianceMatrixEntryRead]
    gap_analysis: list[GapAnalysisEntry]
