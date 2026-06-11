import os
import sys
from datetime import datetime

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import ChatMessage, LearningTopic, TopicComponent

def test_database():
    # Create the Flask application
    app = create_app()
    
    # Create an application context
    with app.app_context():
        # Create all database tables
        db.create_all()
        
        # Test if we can create and query a topic
        topic = LearningTopic(
            title="Test Topic",
            description="A test topic"
        )
        db.session.add(topic)
        db.session.commit()
        
        # Create a component
        component = TopicComponent(
            topic_id=topic.id,
            title="Test Component",
            description="A test component"
        )
        db.session.add(component)
        db.session.commit()
        
        # Create a chat message with topic and component
        message = ChatMessage(
            session_id="test-session-123",
            is_user=True,
            content="This is a test message",
            topic_id=topic.id,
            component_id=component.id
        )
        db.session.add(message)
        db.session.commit()
        
        # Query the message
        saved_message = ChatMessage.query.first()
        print(f"Message: {saved_message.content}")
        print(f"Topic: {saved_message.topic.title}")
        print(f"Component: {saved_message.component.title}")
        
        # Clean up
        db.session.delete(message)
        db.session.delete(component)
        db.session.delete(topic)
        db.session.commit()

if __name__ == "__main__":
    test_db()
