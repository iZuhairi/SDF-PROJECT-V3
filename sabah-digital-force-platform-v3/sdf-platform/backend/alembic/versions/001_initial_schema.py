"""Initial SDF full-stack database schema (26 core tables)

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-06
"""
from alembic import op

revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    from app.core.database import Base
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    from app.core.database import Base
    import app.models  # noqa: F401
    Base.metadata.drop_all(bind=bind)
