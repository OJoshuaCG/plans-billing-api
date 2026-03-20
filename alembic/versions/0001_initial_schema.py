"""Initial schema — todas las tablas del proyecto

Revision ID: 0001
Revises:
Create Date: 2026-03-20 00:00:00.000000

Crea las 14 tablas en orden de dependencia FK:
  1.  users
  2.  organizations
  3.  organization_users
  4.  plans
  5.  features
  6.  plan_features
  7.  feature_overage_config
  8.  feature_tier_pricing
  9.  orders
  10. transactions
  11. subscriptions
  12. subscription_topups
  13. overage_records
  14. usage_records
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # =========================================================================
    # 1. users
    # =========================================================================
    op.create_table(
        "users",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(100), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("is_superuser", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("last_login_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username", name="uq_users_username"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Usuarios del sistema. is_superuser=1 para administradores.",
    )
    op.create_index("idx_users_is_active", "users", ["is_active"])

    # =========================================================================
    # 2. organizations
    # =========================================================================
    op.create_table(
        "organizations",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(30), nullable=True),
        sa.Column("country", sa.String(2), nullable=True),
        sa.Column("timezone", sa.String(50), server_default="UTC", nullable=False),
        sa.Column("is_active", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_organizations_slug"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_org_created_by", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Organizaciones/tenants. Unidad de facturación del sistema.",
    )
    op.create_index("idx_organizations_is_active", "organizations", ["is_active"])

    # =========================================================================
    # 3. organization_users
    # =========================================================================
    op.create_table(
        "organization_users",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("organization_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("user_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("role", sa.Enum("owner", "admin", "member"), server_default="member", nullable=False),
        sa.Column("is_active", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("invited_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("joined_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_org_user"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_ou_organization_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_ou_user_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"], name="fk_ou_invited_by", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Membresía de usuarios en organizaciones con roles internos.",
    )

    # =========================================================================
    # 4. plans
    # =========================================================================
    op.create_table(
        "plans",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(50), nullable=False),
        sa.Column("display_name", sa.String(150), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("tagline", sa.String(255), nullable=True),
        sa.Column("billing_cycle", sa.Enum("monthly", "yearly", "one_time"), server_default="monthly", nullable=False),
        sa.Column("price", sa.Numeric(10, 2), server_default="0.00", nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("is_active", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("is_public", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("is_featured", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("color", sa.String(7), nullable=True),
        sa.Column("sort_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("trial_days", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_plans_slug"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_plans_created_by", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], name="fk_plans_updated_by", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Catálogo maestro de planes. Soft-delete con is_active=0.",
    )
    op.create_index("idx_plans_is_active", "plans", ["is_active"])
    op.create_index("idx_plans_is_public", "plans", ["is_public"])
    op.create_index("idx_plans_sort_order", "plans", ["sort_order"])

    # =========================================================================
    # 5. features
    # =========================================================================
    op.create_table(
        "features",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("display_name", sa.String(150), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "value_type",
            sa.Enum("boolean", "integer", "decimal", "unlimited", "tier", "qualitative"),
            nullable=False,
        ),
        sa.Column("unit", sa.String(30), nullable=True),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("category", sa.String(50), nullable=True),
        sa.Column("sort_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("is_highlighted", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("is_active", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key", name="uq_features_key"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_features_created_by", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], name="fk_features_updated_by", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Catálogo de features/recursos configurables por plan.",
    )
    op.create_index("idx_feature_category_sort", "features", ["category", "sort_order"])
    op.create_index("idx_features_is_active", "features", ["is_active"])

    # =========================================================================
    # 6. plan_features
    # =========================================================================
    op.create_table(
        "plan_features",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("plan_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("limit_value", sa.String(50), nullable=False),
        sa.Column("display_value", sa.String(100), nullable=True),
        sa.Column("is_enabled", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("sort_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_id", "feature_id", name="uq_plan_feature"),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], name="fk_pf_plan_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_pf_feature_id", ondelete="CASCADE"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Asignación de features a planes con su límite/valor.",
    )

    # =========================================================================
    # 7. feature_overage_config
    # =========================================================================
    op.create_table(
        "feature_overage_config",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("plan_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 6), nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_id", "feature_id", name="uq_overage_cfg"),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], name="fk_foc_plan_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_foc_feature_id", ondelete="CASCADE"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Tarifa de overage plana por feature y plan.",
    )

    # =========================================================================
    # 8. feature_tier_pricing
    # =========================================================================
    op.create_table(
        "feature_tier_pricing",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("plan_id", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("tier_from", sa.Numeric(15, 4), nullable=False),
        sa.Column("tier_to", sa.Numeric(15, 4), nullable=True),
        sa.Column("unit_price", sa.Numeric(10, 6), nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("sort_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], name="fk_ftp_plan_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_ftp_feature_id", ondelete="CASCADE"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Precios escalonados por volumen para features con value_type=tier.",
    )
    op.create_index("idx_tier_feature_plan_sort", "feature_tier_pricing", ["feature_id", "plan_id", "sort_order"])

    # =========================================================================
    # 9. orders
    # =========================================================================
    op.create_table(
        "orders",
        sa.Column("id_order", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("organization_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("plan_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("type", sa.Enum("new", "upgrade", "downgrade", "renewal", "topup"), server_default="new", nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), server_default="0.00", nullable=False),
        sa.Column("tax", sa.Numeric(10, 2), server_default="0.00", nullable=False),
        sa.Column("total", sa.Numeric(10, 2), server_default="0.00", nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("status", sa.Enum("pending", "paid", "failed", "refunded", "canceled"), server_default="pending", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_by", mysql.INTEGER(unsigned=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id_order"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_orders_organization_id"),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], name="fk_orders_plan_id"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_orders_created_by", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Órdenes de compra. Historial comercial inmutable.",
    )
    op.create_index("idx_orders_org_status", "orders", ["organization_id", "status"])
    op.create_index("idx_orders_plan_id", "orders", ["plan_id"])

    # =========================================================================
    # 10. transactions
    # =========================================================================
    op.create_table(
        "transactions",
        sa.Column("id_transaction", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_order", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("status", sa.Enum("pending", "success", "failed", "refunded"), server_default="pending", nullable=False),
        sa.Column("payment_method", sa.String(50), nullable=True),
        sa.Column("gateway", sa.String(50), nullable=True),
        sa.Column("external_ref", sa.String(150), nullable=True),
        sa.Column("gateway_response", sa.Text(), nullable=True),
        sa.Column("processed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id_transaction"),
        sa.ForeignKeyConstraint(["id_order"], ["orders.id_order"], name="fk_transactions_id_order"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Intentos de pago por orden. Solo el último success es el cobro definitivo.",
    )
    op.create_index("idx_transactions_order", "transactions", ["id_order"])
    op.create_index("idx_transactions_status", "transactions", ["status"])
    op.create_index("idx_transactions_external_ref", "transactions", ["external_ref"])

    # =========================================================================
    # 11. subscriptions
    # =========================================================================
    op.create_table(
        "subscriptions",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("organization_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("plan_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("status", sa.Enum("trialing", "active", "past_due", "paused", "canceled"), server_default="active", nullable=False),
        sa.Column("current_period_start", sa.TIMESTAMP(), nullable=False),
        sa.Column("current_period_end", sa.TIMESTAMP(), nullable=False),
        sa.Column("trial_ends_at", sa.TIMESTAMP(), nullable=True),
        sa.Column("canceled_at", sa.TIMESTAMP(), nullable=True),
        sa.Column("overage_enabled", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("external_ref", sa.String(100), nullable=True),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("id_order", sa.Integer(), nullable=True),
        sa.Column("id_transaction", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_sub_organization_id"),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], name="fk_sub_plan_id"),
        sa.ForeignKeyConstraint(["id_order"], ["orders.id_order"], name="fk_subscriptions_id_order", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_transaction"], ["transactions.id_transaction"], name="fk_subscriptions_id_transaction", ondelete="SET NULL"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Suscripción activa de una organización a un plan.",
    )
    op.create_index("idx_sub_org_status", "subscriptions", ["organization_id", "status"])
    op.create_index("idx_sub_plan_id", "subscriptions", ["plan_id"])
    op.create_index("idx_sub_period_end", "subscriptions", ["current_period_end"])
    op.create_index("idx_subscriptions_id_order", "subscriptions", ["id_order"])
    op.create_index("idx_subscriptions_id_transaction", "subscriptions", ["id_transaction"])

    # =========================================================================
    # 12. subscription_topups
    # =========================================================================
    op.create_table(
        "subscription_topups",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("subscription_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("period_start", sa.TIMESTAMP(), nullable=False),
        sa.Column("period_end", sa.TIMESTAMP(), nullable=False),
        sa.Column("quantity_added", sa.Numeric(15, 4), nullable=False),
        sa.Column("quantity_used", sa.Numeric(15, 4), server_default="0.0000", nullable=False),
        sa.Column("price_charged", sa.Numeric(10, 2), server_default="0.00", nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("status", sa.Enum("active", "exhausted", "expired"), server_default="active", nullable=False),
        sa.Column("purchased_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("external_ref", sa.String(100), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subscription_id", "feature_id", "period_start", name="uq_topup_active"),
        sa.ForeignKeyConstraint(["subscription_id"], ["subscriptions.id"], name="fk_st_subscription_id"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_st_feature_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Top-up pre-pagado para ampliar el límite de un feature en el ciclo activo.",
    )
    op.create_index("idx_topup_sub_feature_status", "subscription_topups", ["subscription_id", "feature_id", "status"])

    # =========================================================================
    # 13. overage_records
    # =========================================================================
    op.create_table(
        "overage_records",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("subscription_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("period_start", sa.TIMESTAMP(), nullable=False),
        sa.Column("period_end", sa.TIMESTAMP(), nullable=False),
        sa.Column("quantity", sa.Numeric(15, 4), server_default="0.0000", nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 6), nullable=False),
        sa.Column(
            "total_charged",
            sa.Numeric(10, 2),
            sa.Computed("round(quantity * unit_price, 2)", persisted=True),
            nullable=True,
        ),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column("status", sa.Enum("pending", "invoiced", "paid"), server_default="pending", nullable=False),
        sa.Column("invoiced_at", sa.TIMESTAMP(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subscription_id", "feature_id", "period_start", name="uq_overage_cycle"),
        sa.ForeignKeyConstraint(["subscription_id"], ["subscriptions.id"], name="fk_or_subscription_id"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_or_feature_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Exceso de consumo post-pagado. total_charged es columna generada.",
    )
    op.create_index("idx_overage_status", "overage_records", ["status", "period_start"])

    # =========================================================================
    # 14. usage_records
    # =========================================================================
    op.create_table(
        "usage_records",
        sa.Column("id", mysql.INTEGER(unsigned=True), autoincrement=True, nullable=False),
        sa.Column("subscription_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("feature_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("period_start", sa.TIMESTAMP(), nullable=False),
        sa.Column("period_end", sa.TIMESTAMP(), nullable=False),
        sa.Column("quantity", sa.Numeric(15, 4), server_default="0.0000", nullable=False),
        sa.Column("last_updated_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subscription_id", "feature_id", "period_start", name="uq_usage_cycle"),
        sa.ForeignKeyConstraint(["subscription_id"], ["subscriptions.id"], name="fk_ur_subscription_id"),
        sa.ForeignKeyConstraint(["feature_id"], ["features.id"], name="fk_ur_feature_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
        comment="Consumo acumulado por feature y ciclo. Fuente de verdad para gate de límites.",
    )
    op.create_index("idx_usage_feature_period", "usage_records", ["feature_id", "period_start"])


def downgrade() -> None:
    # Eliminar en orden inverso de dependencias FK
    op.drop_table("usage_records")
    op.drop_table("overage_records")
    op.drop_table("subscription_topups")
    op.drop_table("subscriptions")
    op.drop_table("transactions")
    op.drop_table("orders")
    op.drop_table("feature_tier_pricing")
    op.drop_table("feature_overage_config")
    op.drop_table("plan_features")
    op.drop_table("features")
    op.drop_table("plans")
    op.drop_table("organization_users")
    op.drop_table("organizations")
    op.drop_table("users")
