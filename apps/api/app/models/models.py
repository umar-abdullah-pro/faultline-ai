from datetime import datetime, timezone
import uuid
from typing import Any

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


json_type = JSON().with_variant(JSONB, "postgresql")


class Project(Base):
    """Uploaded JavaScript/TypeScript repository project."""

    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    root_path: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    source_files: Mapped[list["SourceFile"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    incidents: Mapped[list["Incident"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class SourceFile(Base):
    """Metadata for a discovered source file inside a project."""

    __tablename__ = "source_files"
    __table_args__ = (
        UniqueConstraint("project_id", "file_path", name="uq_source_files_project_path"),
        Index("ix_source_files_project_id", "project_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    project: Mapped["Project"] = relationship(back_populates="source_files")
    symbols: Mapped[list["Symbol"]] = relationship(
        back_populates="source_file", cascade="all, delete-orphan"
    )


class Analysis(Base):
    """Repository static analysis job."""

    __tablename__ = "analyses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    diagnostics: Mapped[dict[str, Any] | None] = mapped_column(json_type, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="analyses")
    symbols: Mapped[list["Symbol"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    dependencies: Mapped[list["Dependency"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class Symbol(Base):
    """Extracted source code symbol (function, method, class, arrow_function)."""

    __tablename__ = "symbols"
    __table_args__ = (Index("ix_symbols_analysis_id", "analysis_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("source_files.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    symbol_type: Mapped[str] = mapped_column(String(50), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, nullable=False)

    analysis: Mapped["Analysis"] = relationship(back_populates="symbols")
    source_file: Mapped["SourceFile"] = relationship(back_populates="symbols")


class Dependency(Base):
    """Graph edge between source files or symbols."""

    __tablename__ = "dependencies"
    __table_args__ = (
        Index("ix_dependencies_analysis_id", "analysis_id"),
        Index(
            "uq_dependencies_file_level",
            "analysis_id",
            "source_file_id",
            "target_file_id",
            "relationship",
            unique=True,
            postgresql_where=text("source_symbol_id IS NULL AND target_symbol_id IS NULL"),
            sqlite_where=text("source_symbol_id IS NULL AND target_symbol_id IS NULL"),
        ),
        Index(
            "uq_dependencies_symbol_level",
            "analysis_id",
            "source_symbol_id",
            "target_symbol_id",
            "relationship",
            unique=True,
            postgresql_where=text("source_symbol_id IS NOT NULL AND target_symbol_id IS NOT NULL"),
            sqlite_where=text("source_symbol_id IS NOT NULL AND target_symbol_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )
    source_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("source_files.id", ondelete="CASCADE"), nullable=False
    )
    target_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("source_files.id", ondelete="CASCADE"), nullable=False
    )
    source_symbol_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("symbols.id", ondelete="CASCADE"), nullable=True
    )
    target_symbol_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("symbols.id", ondelete="CASCADE"), nullable=True
    )
    relationship_type: Mapped[str] = mapped_column("relationship", String(50), nullable=False)

    analysis: Mapped["Analysis"] = relationship(back_populates="dependencies")


class Incident(Base):
    """Submitted error/stack trace incident."""

    __tablename__ = "incidents"
    __table_args__ = (Index("ix_incidents_project_id", "project_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("analyses.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    stack_trace: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="submitted")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    project: Mapped["Project"] = relationship(back_populates="incidents")
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )


class Finding(Base):
    """AI-generated investigation finding with evidence references."""

    __tablename__ = "findings"
    __table_args__ = (Index("ix_findings_incident_id", "incident_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("source_files.id", ondelete="SET NULL"), nullable=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_fix: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence: Mapped[dict[str, Any]] = mapped_column(json_type, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    incident: Mapped["Incident"] = relationship(back_populates="findings")
