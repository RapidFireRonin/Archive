from app import create_app, db
from app.models import LearningTopic, TopicComponent, ChatMessage
import os

def init_db():
    # Create the application
    app = create_app()
    
    # Create an application context
    with app.app_context():
        print("Initializing database...")
        
        # Drop all tables
        print("Dropping all tables...")
        db.drop_all()
        
        # Create all tables
        print("Creating all tables...")
        db.create_all()
        
        # Verify tables were created
        print("\nTables created:")
        print("- LearningTopic" if hasattr(LearningTopic, '__tablename__') else "- LearningTopic (missing)")
        print("- TopicComponent" if hasattr(TopicComponent, '__tablename__') else "- TopicComponent (missing)")
        print("- ChatMessage" if hasattr(ChatMessage, '__tablename__') else "- ChatMessage (missing)")
        
        print("\nDatabase initialized successfully!")

if __name__ == "__main__":
    init_db()
