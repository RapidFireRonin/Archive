import os
import sys
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fresh_bloomforge.db'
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
    
    def __repr__(self):
        return f"<LearningTopic {self.title}>"

class TopicComponent(db.Model):
    __tablename__ = 'topic_component'
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('learning_topic.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    topic = db.relationship('LearningTopic', backref='components')
    
    def __repr__(self):
        return f"<TopicComponent {self.title}>"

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
    
    def __repr__(self):
        return f"<ChatMessage {self.id}>"

def test_database():
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        
        print("\nTesting database operations...")
        
        try:
            # Create a test topic
            topic = LearningTopic(
                title="Test Topic",
                description="A test topic for database testing"
            )
            db.session.add(topic)
            db.session.commit()
            print(f"✅ Created topic: {topic.title} (ID: {topic.id})")
            
            # Create a test component
            component = TopicComponent(
                topic_id=topic.id,
                title="Test Component",
                description="A test component"
            )
            db.session.add(component)
            db.session.commit()
            print(f"✅ Created component: {component.title} (ID: {component.id})")
            
            # Create a test message
            message = ChatMessage(
                session_id="test-session-123",
                is_user=True,
                content="This is a test message with topic and component",
                topic_id=topic.id,
                component_id=component.id
            )
            db.session.add(message)
            db.session.commit()
            print("✅ Created message with relationships")
            
            # Query the message with relationships
            saved_message = ChatMessage.query.first()
            print(f"\nRetrieved message:")
            print(f"- Content: {saved_message.content}")
            print(f"- Topic: {saved_message.topic.title}")
            print(f"- Component: {saved_message.component.title}")
            
            # Test backref relationships
            print(f"\nTopic has {len(topic.chat_messages)} chat messages")
            print(f"Component has {len(component.chat_messages)} chat messages")
            
            return True
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            db.session.rollback()
            return False
        finally:
            # Clean up
            print("\nCleaning up test data...")
            if 'saved_message' in locals():
                db.session.delete(saved_message)
            if 'component' in locals():
                db.session.delete(component)
            if 'topic' in locals():
                db.session.delete(topic)
            db.session.commit()
            print("✅ Cleanup complete")

if __name__ == "__main__":
    if test_database():
        print("\n✅ All tests passed successfully!")
    else:
        print("\n❌ Tests failed")
