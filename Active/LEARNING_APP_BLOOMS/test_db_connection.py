import sys
import os
from datetime import datetime

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import Flask and extensions
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bloomforge.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Define models
class LearningTopic(db.Model):
    __tablename__ = 'learning_topic'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TopicComponent(db.Model):
    __tablename__ = 'topic_component'
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('learning_topic.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    topic = db.relationship('LearningTopic', backref='components')

class ChatMessage(db.Model):
    __tablename__ = 'chat_message'
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    is_user = db.Column(db.Boolean, nullable=False)
    content = db.Column(db.Text, nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey('learning_topic.id'), nullable=True)
    component_id = db.Column(db.Integer, db.ForeignKey('topic_component.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    topic = db.relationship('LearningTopic', backref='chat_messages')
    component = db.relationship('TopicComponent', backref='chat_messages')

def test_database():
    print("Testing database connection and models...")
    
    with app.app_context():
        try:
            # Create all tables
            print("Creating database tables...")
            db.create_all()
            
            # Create a test topic
            print("\nCreating test topic...")
            topic = LearningTopic(
                title="Test Topic",
                description="A test topic"
            )
            db.session.add(topic)
            db.session.commit()
            print(f"✅ Created topic: {topic.title} (ID: {topic.id})")
            
            # Create a test component
            print("\nCreating test component...")
            component = TopicComponent(
                topic_id=topic.id,
                title="Test Component",
                description="A test component"
            )
            db.session.add(component)
            db.session.commit()
            print(f"✅ Created component: {component.title} (ID: {component.id})")
            
            # Create a test message
            print("\nCreating test message...")
            message = ChatMessage(
                session_id="test-session-123",
                is_user=True,
                content="This is a test message",
                topic_id=topic.id,
                component_id=component.id
            )
            db.session.add(message)
            db.session.commit()
            print(f"✅ Created message with ID: {message.id}")
            
            # Query the data
            print("\nQuerying data...")
            saved_message = ChatMessage.query.first()
            print(f"Retrieved message: {saved_message.content}")
            print(f"- Topic: {saved_message.topic.title}")
            print(f"- Component: {saved_message.component.title}")
            
            # Test relationships
            print("\nTesting relationships...")
            print(f"Topic has {len(topic.chat_messages)} chat messages")
            print(f"Component has {len(component.chat_messages)} chat messages")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            db.session.rollback()
            return False
        finally:
            # Clean up
            print("\nCleaning up test data...")
            db.drop_all()
            print("✅ Cleanup complete")

if __name__ == "__main__":
    if test_database():
        print("\n✅ All tests passed!")
    else:
        print("\n❌ Tests failed")
