# database.py

import logging
from sqlalchemy import Column, Integer, String, DateTime, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    filename="app_debug.log",
    filemode="w",
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

Base = declarative_base()

class Content(Base):
    __tablename__ = 'content'
    id = Column(Integer, primary_key=True)
    body = Column(Text)
    status = Column(String)  # Draft, Scheduled, Published, etc.
    scheduled_date = Column(DateTime)
    assigned_to = Column(String)  # Optional field for workflow
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class SystemConfig(Base):
    __tablename__ = 'system_config'
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True)
    value = Column(Text)

# Initialize the database
engine = create_engine('sqlite:///content_calendar.db', echo=False)
Session = sessionmaker(bind=engine)
Base.metadata.create_all(engine)

# Context manager for database session
@contextmanager
def session_scope():
    """Provide a transactional scope around a series of operations."""
    session = Session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Session rollback because of error: {e}")
        raise
    finally:
        session.close()
