from alembic import context

from app.conversation import models as conversation_models
from app.packs import models as pack_models
from app.config import database_url
from app.database import Base, build_engine
from app.knowledge import models as knowledge_models
from app.models import Language  # Import the mapped table for migration metadata.

if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = build_engine(context.config.attributes.get("database_url") or database_url())
    try:
        with engine.connect() as connection:
            # SQLite batch migrations replace referenced tables. Suspend FK
            # enforcement only on this migration connection, before BEGIN.
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
            try:
                with connection.begin():
                    # Python's SQLite driver may otherwise autocommit DDL.
                    connection.exec_driver_sql("BEGIN IMMEDIATE")
                    context.configure(
                        connection=connection, target_metadata=Base.metadata, transactional_ddl=True,
                    )
                    with context.begin_transaction():
                        context.run_migrations()
                    if connection.exec_driver_sql("PRAGMA foreign_key_check").first() is not None:
                        raise RuntimeError("Migration failed foreign-key validation.")
            finally:
                connection.exec_driver_sql("PRAGMA foreign_keys=ON")
                connection.commit()
    finally:
        engine.dispose()
