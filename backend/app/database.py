from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def build_engine(url: URL, *, page_limit: int | None = None) -> Engine:
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
        if page_limit:
            connection.execute(f"PRAGMA max_page_count={page_limit}")
            connection.execute("PRAGMA temp_store=MEMORY")
            connection.execute("PRAGMA cache_size=-512")

    return engine


def request_engine(request):
    # Hosted requests carry a visitor-specific engine. Only local mode has an app engine.
    if request.app.state.hosted:
        return request.state.visitor.engine
    return request.app.state.engine
