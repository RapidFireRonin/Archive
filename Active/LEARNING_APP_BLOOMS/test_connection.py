from app import create_app, db
from app.models import LearningTopic, TopicComponent, ChatMessage

def test_connection():
    app = create_app()
    with app.app_context():
        try:
            # Test database connection
            db.session.execute('SELECT 1')
            print("✅ Database connection successful")
            
            # Test models
            print("\nTesting models...")
            
            # Create a test topic
            topic = LearningTopic(title="Test Topic", description="Test Description")
            db.session.add(topic)
            db.session.commit()
            print(f"✅ Created topic: {topic.title} (ID: {topic.id})")
            
            # Create a test component
            component = TopicComponent(
                topic_id=topic.id,
                title="Test Component",
                description="Test Component Description"
            )
            db.session.add(component)
            db.session.commit()
            print(f"✅ Created component: {component.title} (ID: {component.id})")
            
            # Create a test message
            message = ChatMessage(
                session_id="test-session",
                is_user=True,
                content="Test message",
                topic_id=topic.id,
                component_id=component.id
            )
            db.session.add(message)
            db.session.commit()
            print(f"✅ Created message with topic and component references")
            
            # Query the message with relationships
            saved_msg = ChatMessage.query.first()
            print(f"\nRetrieved message:")
            print(f"- Content: {saved_msg.content}")
            print(f"- Topic: {saved_msg.topic.title}")
            print(f"- Component: {saved_msg.component.title}")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
        finally:
            # Clean up
            if 'saved_msg' in locals():
                db.session.delete(saved_msg)
            if 'component' in locals():
                db.session.delete(component)
            if 'topic' in locals():
                db.session.delete(topic)
            db.session.commit()

if __name__ == "__main__":
    test_connection()
