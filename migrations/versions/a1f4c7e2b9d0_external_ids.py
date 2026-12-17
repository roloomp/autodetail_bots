"""external ids for products and stores, full_name and brand

Revision ID: a1f4c7e2b9d0
Revises: 3f8a1c9d2b47
Create Date: 2026-12-18 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1f4c7e2b9d0"
down_revision: str | Sequence[str] | None = "3f8a1c9d2b47"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("products", sa.Column("full_name", sa.String(length=1024), nullable=True))
    op.add_column("products", sa.Column("brand", sa.String(length=100), nullable=True))
    for table in ("products", "stores"):
        # server_default заполняет уже существующие строки
        op.add_column(table, sa.Column("source_system", sa.String(length=32), server_default="manual", nullable=False))
        op.add_column(table, sa.Column("external_id", sa.String(length=100), nullable=True))
        op.create_unique_constraint(f"uq_{table}_source_external", table, ["source_system", "external_id"])


def downgrade() -> None:
    """Downgrade schema. Значения новых полей теряются."""
    for table in ("stores", "products"):
        op.drop_constraint(f"uq_{table}_source_external", table, type_="unique")
        op.drop_column(table, "external_id")
        op.drop_column(table, "source_system")
    op.drop_column("products", "brand")
    op.drop_column("products", "full_name")
