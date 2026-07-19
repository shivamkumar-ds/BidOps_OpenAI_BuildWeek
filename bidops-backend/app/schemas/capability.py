"""Pydantic read schemas for capability entities (Certification, Employee, Project)."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import VerificationStatus


class CertificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    certification_name: str
    issuing_authority: str | None
    issue_date: date | None
    expiry_date: date | None
    confidence_score: float | None
    source_document_id: uuid.UUID | None
    verification_status: VerificationStatus
    last_verified_at: datetime | None
    removed_at: datetime | None
    created_at: datetime


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    name: str
    position: str | None
    qualification: str | None
    experience: str | None
    availability: str | None
    skills: list[str] | None
    confidence_score: float | None
    source_document_id: uuid.UUID | None
    verification_status: VerificationStatus
    last_verified_at: datetime | None
    removed_at: datetime | None
    created_at: datetime


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    client: str | None
    industry: str | None
    contract_value: float | None
    duration: str | None
    completion_status: str | None
    similarity_tags: list[str] | None
    confidence_score: float | None
    source_document_id: uuid.UUID | None
    verification_status: VerificationStatus
    last_verified_at: datetime | None
    removed_at: datetime | None
    created_at: datetime


class EquipmentRead(BaseModel):
    """No extraction agent populates this yet (out of M3's three MVP document types) —
    the schema exists so the M4 capability graph can represent this domain, even empty."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    equipment_name: str
    category: str | None
    quantity: int | None
    availability: str | None
    specifications: str | None
    confidence_score: float | None
    source_document_id: uuid.UUID | None
    verification_status: VerificationStatus
    last_verified_at: datetime | None
    removed_at: datetime | None
    created_at: datetime


class FinancialRecordRead(BaseModel):
    """Same status as EquipmentRead — schema exists for the graph; nothing populates it yet."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    financial_year: int | None
    revenue: float | None
    net_worth: float | None
    working_capital: float | None
    credit_rating: str | None
    confidence_score: float | None
    source_document_id: uuid.UUID | None
    verification_status: VerificationStatus
    last_verified_at: datetime | None
    removed_at: datetime | None
    created_at: datetime
