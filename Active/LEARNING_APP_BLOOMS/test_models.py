from app import create_app, db
from app.models import LearningTopic, TopicComponent, ChatMessage
import os

def test_models():
    # Create the application
    app = create_app()
    
    # Create an application context
    with app.app_context():
        # Create the database and tables
        db.create_all()
        
        # Test creating a topic
        topic = LearningTopic(
            title="Test Topic",
            description="A test topic for database testing"
        )
        db.session.add(topic)
        db.session.commit()
        print(f"Created topic: {topic.title} (ID: {topic.id})")
        
        # Test creating a component
        component = TopicComponent(
            topic_id=topic.id,
            title="Test Component",
            description="A test component"
        )
        db.session.add(component)
        db.session.commit()
        print(f"Created component: {component.title} (ID: {component.id})")
        
        # Test creating a chat message
        message = ChatMessage(
            session_id="test-session-123",
            is_user=True,
            content="This is a test message with topic and component",
            topic_id=topic.id,
            component_id=component.id
        )
        db.session.add(message)
        db.session.commit()
        print(f"Created message: {message.content}")
        
        # Query the message with relationships
        saved_message = ChatMessage.query.first()
        print(f"\nRetrieved message:")
        print(f"- Content: {saved_message.content}")
        print(f"- Topic: {saved_message.topic.title}")
        print(f"- Component: {saved_message.component.title}")
        
        # Clean up
        db.session.delete(saved_message)
        db.session.delete(component)
        db.session.delete(topic)
        db.session.commit()
        print("\nTest data cleaned up")

if __name__ == "__main__":
    test_models()
