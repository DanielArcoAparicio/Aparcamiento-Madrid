"""Initial schema with spatial tables

Revision ID: 001
Revises: None
Create Date: 2026-02-12

"""
from typing import Sequence, Union

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")

    # SER Zones
    op.create_table(
        "ser_zones",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("zone_code", sa.String(10), unique=True, index=True),
        sa.Column("zone_name", sa.String(255)),
        sa.Column(
            "zone_type",
            sa.Enum("ser_verde", "ser_azul", "zbedep", "free", "unregulated", name="zonetype"),
            index=True,
        ),
        sa.Column("district", sa.String(100)),
        sa.Column("neighborhood", sa.String(100)),
        sa.Column(
            "geometry",
            geoalchemy2.Geometry("MULTIPOLYGON", srid=4326),
            nullable=False,
        ),
    )

    # Parking Spaces (line segments)
    op.create_table(
        "parking_spaces",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("zone_code", sa.String(10), index=True),
        sa.Column(
            "space_type",
            sa.Enum("ser_verde", "ser_azul", "zbedep", "free", "unregulated", name="zonetype", create_type=False),
            index=True,
        ),
        sa.Column("street_name", sa.String(500)),
        sa.Column(
            "geometry",
            geoalchemy2.Geometry("LINESTRING", srid=4326),
            nullable=False,
        ),
    )

    # Streets
    op.create_table(
        "streets",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("street_code", sa.String(10), index=True),
        sa.Column("street_class", sa.String(50)),
        sa.Column("street_particle", sa.String(20)),
        sa.Column("street_name", sa.String(255)),
        sa.Column("full_name", sa.String(500), index=True),
        sa.Column("district", sa.String(100)),
        sa.Column("neighborhood", sa.String(100)),
    )

    # Street Segments
    op.create_table(
        "street_segments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("street_code", sa.String(10), index=True),
        sa.Column("range_type", sa.String(10)),
        sa.Column("range_start", sa.Integer()),
        sa.Column("range_end", sa.Integer()),
        sa.Column("zone_code", sa.String(10), index=True),
        sa.Column("postal_code", sa.String(10)),
        sa.Column(
            "geometry",
            geoalchemy2.Geometry("LINESTRING", srid=4326),
        ),
    )

    # Portals (address points)
    op.create_table(
        "portals",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("street_code", sa.String(10), index=True),
        sa.Column("street_name", sa.String(500)),
        sa.Column("number", sa.Integer()),
        sa.Column("qualifier", sa.String(5)),
        sa.Column("postal_code", sa.String(10)),
        sa.Column("district", sa.String(100)),
        sa.Column("neighborhood", sa.String(100)),
        sa.Column("zone_code", sa.String(10), index=True),
        sa.Column(
            "geometry",
            geoalchemy2.Geometry("POINT", srid=4326),
            nullable=False,
        ),
    )

    # Parking Meters
    op.create_table(
        "parking_meters",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("zone_code", sa.String(10), index=True),
        sa.Column("address", sa.String(500)),
        sa.Column("meter_type", sa.String(100)),
        sa.Column(
            "geometry",
            geoalchemy2.Geometry("POINT", srid=4326),
            nullable=False,
        ),
    )

    # Trigram index for fuzzy street search
    op.execute(
        "CREATE INDEX idx_streets_name_trgm ON streets USING GIN (full_name gin_trgm_ops)"
    )

    # Spatial indexes (GeoAlchemy2 creates them automatically, but explicit for clarity)
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_ser_zones_geom ON ser_zones USING GIST (geometry)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_portals_geom ON portals USING GIST (geometry)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_parking_spaces_geom ON parking_spaces USING GIST (geometry)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_parking_meters_geom ON parking_meters USING GIST (geometry)"
    )


def downgrade() -> None:
    op.drop_table("parking_meters")
    op.drop_table("portals")
    op.drop_table("street_segments")
    op.drop_table("streets")
    op.drop_table("parking_spaces")
    op.drop_table("ser_zones")
    op.execute("DROP TYPE IF EXISTS zonetype")
