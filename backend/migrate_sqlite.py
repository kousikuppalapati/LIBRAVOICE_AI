"""Copy a read-only SQLite snapshot into a dedicated, empty PostgreSQL database."""
import argparse
import os
from pathlib import Path

from sqlalchemy import create_engine, inspect, select, text
from database import Base
import models  # registers the source catalogue and call schemas
import agent_settings
import management
import insights


def migrate(path, destination):
    if not path.is_file():
        raise ValueError("Source SQLite database was not found.")
    source = create_engine("sqlite:///" + path.resolve().as_uri() + "?mode=ro&uri=true")
    counts = {}
    try:
        with source.connect() as src, destination.begin() as dst:
            src.exec_driver_sql("BEGIN")
            names = set(inspect(src).get_table_names()) - {"sqlite_sequence"}
            unknown = names - set(Base.metadata.tables)
            if unknown:
                raise ValueError("Unmapped source tables require review: " + ", ".join(sorted(unknown)))
            if dst.dialect.name == "postgresql":
                dst.execute(text("select pg_advisory_xact_lock(63870934)"))
            Base.metadata.create_all(dst)
            for table in Base.metadata.sorted_tables:
                if dst.execute(select(table).limit(1)).first():
                    raise ValueError("Destination must be empty. Existing records were preserved.")
            for table in Base.metadata.sorted_tables:
                if table.name not in names:
                    continue
                source_columns={c["name"] for c in inspect(src).get_columns(table.name)}
                if source_columns!=set(table.c.keys()):
                    raise ValueError("Schema mismatch in "+table.name)
                rows=src.execute(select(table).order_by(*table.primary_key)).mappings()
                count=0
                for batch in rows.partitions(250):
                    dst.execute(table.insert(),[dict(r) for r in batch])
                    count+=len(batch)
                from sqlalchemy import func
                if dst.scalar(select(func.count()).select_from(table))!=count:
                    raise ValueError("Verification failed for "+table.name)
                if count and dst.dialect.name == "postgresql" and "id" in table.primary_key.columns:
                    dst.execute(text("select setval(pg_get_serial_sequence(:name,'id'), :last, true)"),
                                {"name":table.name,"last":dst.scalar(select(func.max(table.c.id)))})
                counts[table.name]=count
    finally:
        source.dispose()
    return counts


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sqlite_snapshot",type=Path)
    args=parser.parse_args()
    target=os.environ.get("MIGRATION_DATABASE_URL","")
    if not target.startswith("postgresql+psycopg://"):
        raise SystemExit("Set MIGRATION_DATABASE_URL securely to a dedicated PostgreSQL database.")
    engine=create_engine(target,hide_parameters=True)
    try:
        for table,count in migrate(args.sqlite_snapshot,engine).items():
            print(table,count)
    finally:
        engine.dispose()
