from flask import jsonify, request, current_app
from app import db
from app.models import LearningTopic, TopicComponent, LearningContent, ChatMessage
from app.api import bp
from app.services import generate_learning_content, get_chat_response
import uuid
from datetime import datetime

@bp.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages and return AI responses with optional component suggestions."""
    data = request.get_json()
    message = data.get('message')
    session_id = data.get('session_id', str(uuid.uuid4()))
    current_topic = data.get('current_topic')
    current_component = data.get('current_component')
    bloom_level = data.get('bloom_level', 'remember')
    
    if not message:
        return jsonify({'error': 'No message provided'}), 400
    
    try:
        # Get AI response with context
        context = {
            'current_topic': current_topic,
            'current_component': current_component,
            'bloom_level': bloom_level,
            'session_id': session_id
        }
        
        ai_response = get_chat_response(message, context=context)
        
        # Save messages to database
        user_msg = ChatMessage(
            session_id=session_id,
            is_user=True,
            content=message,
            topic_id=current_topic,
            component_id=current_component
        )
        db.session.add(user_msg)
        
        ai_msg = ChatMessage(
            session_id=session_id,
            is_user=False,
            content=ai_response.get('text', ''),
            topic_id=current_topic,
            component_id=current_component
        )
        db.session.add(ai_msg)
        db.session.commit()
        
        # Prepare response
        response_data = {
            'response': ai_response.get('text', ''),
            'response_id': ai_response.get('response_id', str(uuid.uuid4())),
            'session_id': session_id,
            'suggested_components': ai_response.get('suggested_components')
        }
        
        # If this is a new topic creation, include the topic ID
        if 'new_topic_id' in ai_response:
            response_data['topic_created'] = True
            response_data['topic_id'] = ai_response['new_topic_id']
        
        return jsonify(response_data)
        
    except Exception as e:
        current_app.logger.error(f'Error in chat: {str(e)}')
        return jsonify({'error': 'An error occurred while processing your message'}), 500

@bp.route('/topics', methods=['POST'])
def create_topic():
    """Create a new learning topic with components."""
    data = request.get_json()
    
    if not data.get('title'):
        return jsonify({'error': 'Title is required'}), 400
    
    try:
        # Create topic
        topic = LearningTopic(
            title=data['title'],
            description=data.get('description', '')
        )
        db.session.add(topic)
        db.session.flush()  # Get the topic ID without committing
        
        # Create components
        for i, component_data in enumerate(data.get('components', [])):
            component = TopicComponent(
                topic_id=topic.id,
                title=component_data['title'],
                description=component_data.get('description', ''),
                order=i
            )
            db.session.add(component)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Topic created successfully',
            'topic': topic.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Error creating topic: {str(e)}')
        return jsonify({'error': 'Failed to create topic'}), 500

@bp.route('/topics', methods=['GET'])
def get_topics():
    """Get all learning topics."""
    try:
        topics = LearningTopic.query.order_by(LearningTopic.created_at.desc()).all()
        return jsonify({
            'topics': [topic.to_dict() for topic in topics]
        })
    except Exception as e:
        current_app.logger.error(f'Error fetching topics: {str(e)}')
        return jsonify({'error': 'Failed to fetch topics'}), 500

@bp.route('/topics/<int:topic_id>', methods=['GET'])
def get_topic(topic_id):
    """Get a specific topic with its components."""
    try:
        topic = LearningTopic.query.get_or_404(topic_id)
        return jsonify({
            'topic': topic.to_dict(),
            'components': [comp.to_dict() for comp in topic.components]
        })
    except Exception as e:
        current_app.logger.error(f'Error fetching topic {topic_id}: {str(e)}')
        return jsonify({'error': 'Failed to fetch topic'}), 500

@bp.route('/components/<int:component_id>/content/<string:bloom_level>', methods=['GET'])
def get_or_generate_content(component_id, bloom_level):
    """Get existing content or generate new content for a component and Bloom's level."""
    if bloom_level not in [level[0] for level in LearningContent.BLOOM_LEVELS]:
        return jsonify({'error': 'Invalid Bloom\'s level'}), 400
    
    try:
        # Try to get existing content
        content = LearningContent.query.filter_by(
            component_id=component_id,
            bloom_level=bloom_level
        ).first()
        
        if content:
            return jsonify(content.to_dict())
            
        # Generate new content if none exists
        component = TopicComponent.query.get_or_404(component_id)
        topic = LearningTopic.query.get_or_404(component.topic_id)
        
        generated_content = generate_learning_content(
            topic.title,
            component.title,
            bloom_level
        )
        
        # Save generated content
        new_content = LearningContent(
            component_id=component_id,
            bloom_level=bloom_level,
            content=generated_content
        )
        db.session.add(new_content)
        db.session.commit()
        
        return jsonify(new_content.to_dict())
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Error in get_or_generate_content: {str(e)}')
        return jsonify({'error': 'Failed to process content'}), 500

@bp.route('/chat/history/<string:session_id>', methods=['GET'])
def get_chat_history(session_id):
    """Get chat history for a session."""
    try:
        messages = ChatMessage.query.filter_by(
            session_id=session_id
        ).order_by(ChatMessage.created_at.asc()).all()
        
        return jsonify({
            'messages': [msg.to_dict() for msg in messages]
        })
    except Exception as e:
        current_app.logger.error(f'Error fetching chat history: {str(e)}')
        return jsonify({'error': 'Failed to fetch chat history'}), 500
