
"""Initialize database tables."""

from app.db.models import Submission
from app.db.session import Base, engine


def init_database() -> None:
    """Create all tables defined by the SQLAlchemy models."""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_database()
