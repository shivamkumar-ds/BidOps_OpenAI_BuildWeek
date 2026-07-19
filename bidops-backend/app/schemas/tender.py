"""Pydantic schemas for Tender and Requirement."""

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models.enums import RequirementType


class TenderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mission_id: uuid.UUID
    tender_name: str | None
    organization: str | None
    closing_date: date | None
    uploaded_document: uuid.UUID | None
    processing_status: str | None


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tender_id: uuid.UUID
    requirement_type: RequirementType
    description: str | None
    mandatory: bool
    source_page: int | None
    confidence: float | None


class TenderWithRequirements(BaseModel):
    tender: TenderRead
    requirements: list[RequirementRead]
