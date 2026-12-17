"""accept incomplete and irregular data from external systems, hide inactive records

Revision ID: e5c8a1d6f3b4
Revises: d4b7f0c5e2a3
Create Date: 2026-12-18 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e5c8a1d6f3b4"
down_revision: str | Sequence[str] | None = "d4b7f0c5e2a3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# таблица, колонка, старый тип, новый тип
TYPES: list[tuple[str, str, sa.types.TypeEngine, sa.types.TypeEngine]] = [
    ("products", "article", sa.String(50), sa.String(255)),
    ("products", "name", sa.String(255), sa.String(1024)),
    ("products", "manufacturer", sa.String(100), sa.String(255)),
    ("products", "full_name", sa.String(1024), sa.Text()),
    ("products", "brand", sa.String(100), sa.String(255)),
    ("stores", "name", sa.String(100), sa.String(255)),
    ("stores", "address", sa.String(255), sa.String(1024)),
    ("stores", "city", sa.String(100), sa.String(255)),
    ("stores", "phone", sa.String(30), sa.String(100)),
    ("inventory", "quantity", sa.Integer(), sa.Numeric(15, 3)),
    ("inventory", "available_quantity", sa.Integer(), sa.Numeric(15, 3)),
    ("product_prices", "amount", sa.Numeric(10, 2), sa.Numeric(15, 2)),
]

OPTIONAL = [
    ("products", "article"),
    ("products", "manufacturer"),
    ("products", "category_id"),
    ("stores", "address"),
    ("stores", "city"),
]

CHECKS = [
    ("ck_inventory_quantity", "inventory", "quantity >= 0"),
    ("ck_inventory_available_quantity", "inventory", "available_quantity >= 0"),
    ("ck_product_prices_amount", "product_prices", "amount >= 0"),
]


def upgrade() -> None:
    """Upgrade schema."""
    for name, table, _ in CHECKS:
        op.drop_constraint(name, table, type_="check")
    for table, column, old, new in TYPES:
        op.alter_column(table, column, existing_type=old, type_=new)
    for table, column in OPTIONAL:
        op.alter_column(table, column, nullable=True)
    for table in ("products", "stores"):
        op.add_column(table, sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False))


def downgrade() -> None:
    """Downgrade schema. Признак is_active теряется: скрытые товары и магазины снова станут видны."""
    # приведение к integer молча округлило бы дробные остатки, поэтому проверяем заранее.
    # Пустые и отрицательные значения и слишком длинные строки PostgreSQL отклонит сам.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM inventory
                WHERE quantity <> trunc(quantity) OR available_quantity <> trunc(available_quantity)
            ) THEN
                RAISE EXCEPTION 'downgrade stopped: inventory has fractional quantities';
            END IF;
        END $$
    """)
    for table in ("stores", "products"):
        op.drop_column(table, "is_active")
    for table, column in OPTIONAL:
        op.alter_column(table, column, nullable=False)
    for table, column, old, new in TYPES:
        op.alter_column(table, column, existing_type=new, type_=old)
    for name, table, condition in CHECKS:
        op.create_check_constraint(name, table, condition)
