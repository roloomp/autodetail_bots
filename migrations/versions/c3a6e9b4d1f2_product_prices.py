"""move products.price to product_prices

Revision ID: c3a6e9b4d1f2
Revises: b2e5d8f3c0a1
Create Date: 2026-12-18 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3a6e9b4d1f2"
down_revision: str | Sequence[str] | None = "b2e5d8f3c0a1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "product_prices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("characteristic_id", sa.Integer(), nullable=True),
        sa.Column("price_type", sa.String(length=32), server_default="retail", nullable=False),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="RUB", nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount >= 0", name="ck_product_prices_amount"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["characteristic_id", "product_id"],
            ["product_characteristics.id", "product_characteristics.product_id"],
            name="fk_product_prices_characteristic",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "product_id",
            "characteristic_id",
            "price_type",
            "currency",
            "valid_from",
            name="uq_product_prices_version",
            postgresql_nulls_not_distinct=True,
        ),
    )
    # Настоящая дата старых цен неизвестна. Начало эпохи означает «действовала до любой датированной цены».
    op.execute("""
        INSERT INTO product_prices (product_id, price_type, amount, currency, valid_from)
        SELECT id, 'retail', price, 'RUB', TIMESTAMPTZ '1970-01-01 00:00:00+00'
        FROM products
    """)
    op.drop_column("products", "price")


def downgrade() -> None:
    """Downgrade schema. В products возвращается действующая цена, история и прочие типы цен теряются."""
    op.add_column("products", sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=True))
    op.execute("""
        UPDATE products AS p
        SET price = (
            SELECT pp.amount
            FROM product_prices AS pp
            WHERE pp.product_id = p.id
              AND pp.characteristic_id IS NULL
              AND pp.price_type = 'retail'
              AND pp.currency = 'RUB'
              AND pp.valid_from <= now()
            ORDER BY pp.valid_from DESC
            LIMIT 1
        )
    """)
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM products WHERE price IS NULL) THEN
                RAISE EXCEPTION 'downgrade stopped: some products have no current retail price';
            END IF;
        END $$
    """)
    op.alter_column("products", "price", nullable=False)
    op.drop_table("product_prices")
