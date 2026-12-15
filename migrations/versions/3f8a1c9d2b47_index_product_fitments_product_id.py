"""index product_fitments.product_id

Revision ID: 3f8a1c9d2b47
Revises: bc7117220afb
Create Date: 2026-12-14 14:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f8a1c9d2b47"
down_revision: str | Sequence[str] | None = "bc7117220afb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(op.f("ix_product_fitments_product_id"), "product_fitments", ["product_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_product_fitments_product_id"), table_name="product_fitments")
