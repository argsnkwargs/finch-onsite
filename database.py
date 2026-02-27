from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///intakes.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_add_citation_columns():
    from sqlalchemy import text
    stmts = [
        "ALTER TABLE parties ADD COLUMN citation TEXT",
        "ALTER TABLE insurance_policies ADD COLUMN citation TEXT",
        "ALTER TABLE injuries ADD COLUMN citation TEXT",
        "ALTER TABLE treatments ADD COLUMN citation TEXT",
    ]
    with engine.connect() as conn:
        for stmt in stmts:
            try:
                conn.execute(text(stmt))
                conn.commit()
            except Exception:
                pass  # Column already exists


def init_db():
    from models import Party, InsurancePolicy, Intake, Injury, Treatment  # noqa: F401 — ensures models are registered
    Base.metadata.create_all(bind=engine)
    _migrate_add_citation_columns()
