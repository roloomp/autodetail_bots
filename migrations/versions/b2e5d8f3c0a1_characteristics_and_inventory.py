"""product characteristics and available stock

Revision ID: b2e5d8f3c0a1
Revises: a1f4c7e2b9d0
Create Date: 2026-12-18 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2e5d8f3c0a1"
down_revision: str | Sequence[str] | None = "a1f4c7e2b9d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "product_characteristics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_system", sa.String(length=32), server_default="manual", nullable=False),
        sa.Column("external_id", sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "source_system", "external_id", name="uq_product_characteristics_external"),
        sa.UniqueConstraint("id", "product_id", name="uq_product_characteristics_id_product"),
    )

    op.add_column("inventory", sa.Column("characteristic_id", sa.Integer(), nullable=True))
    op.add_column("inventory", sa.Column("available_quantity", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_inventory_characteristic",
        "inventory",
        "product_characteristics",
        ["characteristic_id", "product_id"],
        ["id", "product_id"],
    )
    # сначала новое ограничение, потом удаляем старое: строки всё время защищены от дублей
    op.create_unique_constraint(
        "uq_inventory_product_store_characteristic",
        "inventory",
        ["product_id", "store_id", "characteristic_id"],
        postgresql_nulls_not_distinct=True,
    )
    op.drop_constraint("inventory_product_id_store_id_key", "inventory", type_="unique")
    op.create_check_constraint("ck_inventory_quantity", "inventory", "quantity >= 0")
    op.create_check_constraint("ck_inventory_available_quantity", "inventory", "available_quantity >= 0")


def downgrade() -> None:
    """Downgrade schema."""
    # в старой схеме одна строка на товар и магазин: остатки по характеристикам молча не выбрасываем
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM inventory WHERE characteristic_id IS NOT NULL) THEN
                RAISE EXCEPTION 'downgrade stopped: inventory has rows with characteristics';
            END IF;
        END $$
    """)
    op.drop_constraint("ck_inventory_available_quantity", "inventory", type_="check")
    op.drop_constraint("ck_inventory_quantity", "inventory", type_="check")
    op.create_unique_constraint("inventory_product_id_store_id_key", "inventory", ["product_id", "store_id"])
    op.drop_constraint("uq_inventory_product_store_characteristic", "inventory", type_="unique")
    op.drop_constraint("fk_inventory_characteristic", "inventory", type_="foreignkey")
    op.drop_column("inventory", "available_quantity")
    op.drop_column("inventory", "characteristic_id")
    op.drop_table("product_characteristics")
