from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class CustomerAccount(Base):
    __tablename__ = "customer_accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    industry = Column(String(100), nullable=True)
    tier = Column(String(40), nullable=False, default="enterprise")
    account_manager_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(30), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", back_populates="customer_account", foreign_keys="User.customer_account_id")
    programs = relationship("Program", back_populates="customer_account", cascade="all, delete-orphan")


class Site(Base):
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    code = Column(String(50), unique=True, nullable=False, index=True)
    country = Column(String(80), nullable=False)
    city = Column(String(80), nullable=False)
    timezone = Column(String(60), nullable=False, default="UTC")
    site_type = Column(String(50), nullable=False, default="manufacturing")
    is_active = Column(Boolean, default=True, nullable=False)

    projects = relationship("Project", back_populates="site")
    production_lines = relationship("ProductionLine", back_populates="site", cascade="all, delete-orphan")


class Program(Base):
    __tablename__ = "programs"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    customer_account_id = Column(
        Integer, ForeignKey("customer_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(40), nullable=False, default="active", index=True)
    health_status = Column(String(20), nullable=False, default="green")  # green | amber | red
    start_date = Column(Date, nullable=True)
    target_end_date = Column(Date, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer_account = relationship("CustomerAccount", back_populates="programs")
    projects = relationship("Project", back_populates="program", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    program_id = Column(Integer, ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False, index=True)
    manager_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    npi_stage = Column(String(30), nullable=False, default="concept")  # concept | evt | dvt | pvt | mp
    status = Column(String(40), nullable=False, default="active", index=True)
    health_status = Column(String(20), nullable=False, default="green")
    priority = Column(String(20), nullable=False, default="normal")
    progress_pct = Column(Float, nullable=False, default=0.0)
    description = Column(Text, nullable=True)
    start_date = Column(Date, nullable=True)
    target_date = Column(Date, nullable=True)
    actual_completion_date = Column(Date, nullable=True)
    is_archived = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    program = relationship("Program", back_populates="projects")
    site = relationship("Site", back_populates="projects")
    milestones = relationship("Milestone", back_populates="project", cascade="all, delete-orphan")
    work_orders = relationship("WorkOrder", back_populates="project", cascade="all, delete-orphan")
    user_access = relationship("UserProjectAccess", back_populates="project", cascade="all, delete-orphan")


class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    stage_gate = Column(String(40), nullable=True)
    due_date = Column(Date, nullable=False)
    completed_date = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="pending")  # pending | in_progress | completed | delayed
    approval_status = Column(String(30), nullable=False, default="pending")
    progress_pct = Column(Float, nullable=False, default=0.0)
    depends_on_id = Column(Integer, ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sort_order = Column(Integer, nullable=False, default=0)

    project = relationship("Project", back_populates="milestones")


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    wo_number = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False, index=True)
    production_line_id = Column(
        Integer, ForeignKey("production_lines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    part_number = Column(String(80), nullable=False, index=True)
    quantity_planned = Column(Integer, nullable=False, default=0)
    quantity_completed = Column(Integer, nullable=False, default=0)
    status = Column(String(30), nullable=False, default="planned", index=True)
    priority = Column(String(20), nullable=False, default="normal")
    scheduled_start = Column(DateTime(timezone=True), nullable=True)
    scheduled_end = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="work_orders")
    production_records = relationship("ProductionRecord", back_populates="work_order", cascade="all, delete-orphan")
