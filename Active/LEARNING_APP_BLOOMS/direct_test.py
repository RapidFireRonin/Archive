import sys
import os
from datetime import datetime

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up SQLAlchemy
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Create SQLite database in memory for testing
DATABASE_URI = 'sqlite:///test_direct.db'
engine = create_engine(DATABASE_URI)
Session = sessionmaker(bind=engine)
session = Session()
Base = declarative_base()

# Define models
class LearningTopic(Base):
    __tablename__ = 'learning_topic'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<LearningTopic(id={self.id}, title='{self.title}')>"

class TopicComponent(Base):
    __tablename__ = 'topic_component'
    
    id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('learning_topic.id'), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    topic = relationship('LearningTopic', back_populates='components')
    
    def __repr__(self):
        return f"<TopicComponent(id={self.id}, title='{self.title}')>"

class ChatMessage(Base):
    __tablename__ = 'chat_message'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(100), nullable=False, index=True)
    is_user = Column(Boolean, nullable=False)
    content = Column(Text, nullable=False)
    topic_id = Column(Integer, ForeignKey('learning_topic.id'), nullable=True)
    component_id = Column(Integer, ForeignKey('topic_component.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    topic = relationship('LearningTopic', back_populates='chat_messages')
    component = relationship('TopicComponent', back_populates='chat_messages')
    
    def __repr__(self):
        return f"<ChatMessage(id={self.id}, content='{self.content[:20]}...')>"

# Set up back-references
LearningTopic.components = relationship('TopicComponent', back_populates='topic', cascade='all, delete-orphan')
LearningTopic.chat_messages = relationship('ChatMessage', back_populates='topic', cascade='all, delete-orphan')
TopicComponent.chat_messages = relationship('ChatMessage', back_populates='component', cascade='all, delete-orphan')

def test_direct():
    print("Testing direct SQLAlchemy connection...")
    
    try:
        # Create all tables
        print("Creating database tables...")
        Base.metadata.create_all(engine)
        
        # Create a test topic
        print("\nCreating test topic...")
        topic = LearningTopic(
            title="Direct Test Topic",
            description="A test topic created directly"
        )
        session.add(topic)
        session.commit()
        print(f"✅ Created topic: {topic}")
        
        # Create a test component
        print("\nCreating test component...")
        component = TopicComponent(
            topic_id=topic.id,
            title="Direct Test Component",
            description="A test component created directly"
        )
        session.add(component)
        session.commit()
        print(f"✅ Created component: {component}")
        
        # Create a test message
        print("\nCreating test message...")
        message = ChatMessage(
            session_id="direct-test-session",
            is_user=True,
            content="This is a direct test message with topic and component",
            topic_id=topic.id,
            component_id=component.id
        )
        session.add(message)
        session.commit()
        print(f"✅ Created message: {message}")
        
        # Query the message with relationships
        print("\nQuerying data...")
        saved_message = session.query(ChatMessage).first()
        print(f"Retrieved message: {saved_message}")
        print(f"- Content: {saved_message.content}")
        print(f"- Topic: {saved_message.topic.title}")
        print(f"- Component: {saved_message.component.title}")
        
        # Test backref relationships
        print("\nTesting relationships...")
        print(f"Topic has {len(topic.chat_messages)} chat messages")
        print(f"Component has {len(component.chat_messages)} chat messages")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        session.rollback()
        return False
    finally:
        # Clean up
        print("\nCleaning up test data...")
        session.close()
        if os.path.exists('test_direct.db'):
            os.remove('test_direct.db')
        print("✅ Cleanup complete")

if __name__ == "__main__":
    if test_direct():
        print("\n✅ All tests passed successfully!")
    else:
        print("\n❌ Tests failed")
