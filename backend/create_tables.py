from app.database import Base, engine
from app import models  # noqa: F401  (registers the models)

Base.metadata.create_all(bind=engine)
print("Tables created:", ", ".join(Base.metadata.tables.keys()))