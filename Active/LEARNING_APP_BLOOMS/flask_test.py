from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test_flask.db'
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

# Routes
@app.route('/')
def index():
    return "Flask test application is running!"

@app.route('/test-db')
def test_db():
    try:
        # Create all tables
        db.create_all()
        
        # Create test data
        topic = LearningTopic(title="Test Topic", description="Test Description")
        db.session.add(topic)
        db.session.commit()
        
        component = TopicComponent(
            topic_id=topic.id,
            title="Test Component",
            description="Test Component Description"
        )
        db.session.add(component)
        db.session.commit()
        
        message = ChatMessage(
            session_id="test-session-123",
            is_user=True,
            content="Test message content",
            topic_id=topic.id,
            component_id=component.id
        )
        db.session.add(message)
        db.session.commit()
        
        # Query the data
        saved_message = ChatMessage.query.first()
        
        result = {
            'message': 'Database test successful!',
            'message_id': saved_message.id,
            'content': saved_message.content,
            'topic': saved_message.topic.title,
            'component': saved_message.component.title
        }
        
        # Clean up
        db.session.delete(message)
        db.session.delete(component)
        db.session.delete(topic)
        db.session.commit()
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Remove existing database
    if os.path.exists('test_flask.db'):
        os.remove('test_flask.db')
    
    # Run the app
    app.run(debug=True, port=5001)
