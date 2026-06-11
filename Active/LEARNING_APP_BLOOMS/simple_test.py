import os
import sys
from datetime import datetime

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up SQLAlchemy
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Database setup
DATABASE_URI = 'sqlite:///simple_test.db'
engine = create_engine(DATABASE_URI, echo=True)
Session = sessionmaker(bind=engine)
session = Session()
Base = declarative_base()

# Define a simple model
class SimpleModel(Base):
    __tablename__ = 'simple_model'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    value = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<SimpleModel(id={self.id}, name='{self.name}', value={self.value})>"

def test_simple():
    print("Testing simple database operations...")
    
    # Remove existing database file if it exists
    if os.path.exists('simple_test.db'):
        os.remove('simple_test.db')
    
    try:
        # Create all tables
        print("\nCreating database tables...")
        Base.metadata.create_all(engine)
        
        # Create a test record
        print("\nCreating test record...")
        record = SimpleModel(name="Test Record", value=42)
        session.add(record)
        session.commit()
        print(f"✅ Created record: {record}")
        
        # Query the record
        print("\nQuerying data...")
        saved_record = session.query(SimpleModel).first()
        print(f"Retrieved record: {saved_record}")
        
        # Update the record
        print("\nUpdating record...")
        saved_record.value = 100
        session.commit()
        print(f"✅ Updated record: {saved_record}")
        
        # Query again to verify update
        updated_record = session.query(SimpleModel).first()
        print(f"Verified update - value is now: {updated_record.value}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        session.rollback()
        return False
    finally:
        # Clean up
        print("\nCleaning up...")
        session.close()
        if os.path.exists('simple_test.db'):
            os.remove('simple_test.db')
        print("✅ Cleanup complete")

if __name__ == "__main__":
    if test_simple():
        print("\n✅ All tests passed!")
    else:
        print("\n❌ Tests failed")
