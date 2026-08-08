# src/app/models/pipeline.py
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from sqlalchemy import String, ForeignKey, Text, Integer, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from smart_data_pipeline.database import Base


class UserRole(str, Enum):
    ADMIN = "admin"
    DATA_ENGINEER = "data_engineer"


class JobStatus(str, Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


# 1. User Model
class UserTable(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.DATA_ENGINEER, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # One-to-Many Relationship: User has many Jobs
    jobs: Mapped[List["ProcessingJobTable"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan"
    )


# 2. Pipeline Job Tracking Model
class ProcessingJobTable(Base):
    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[JobStatus] = mapped_column(SQLEnum(JobStatus), default=JobStatus.QUEUED, nullable=False)

    # Audit Metrics
    total_records: Mapped[int] = mapped_column(Integer, default=0)
    processed_records: Mapped[int] = mapped_column(Integer, default=0)
    failed_records: Mapped[int] = mapped_column(Integer, default=0)
    error_log: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Foreign Key Linking to Owner User
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    owner: Mapped["UserTable"] = relationship(back_populates="jobs")
    records: Mapped[List["ProcessedRecordTable"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan"
    )


# 3. Transformed Data Output Model
class ProcessedRecordTable(Base):
    __tablename__ = "processed_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False)

    # Payload Fields
    entity_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    metric_value: Mapped[float] = mapped_column(nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationship back to Job
    job: Mapped["ProcessingJobTable"] = relationship(back_populates="records")