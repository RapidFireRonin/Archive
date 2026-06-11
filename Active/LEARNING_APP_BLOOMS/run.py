from app import create_app, db
from app.models import LearningTopic, TopicComponent, LearningContent, ChatMessage
import os
from flask import jsonify

# Create the application instance
app = create_app()

# Create a shell context that adds the database instance and models to the shell session
@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'LearningTopic': LearningTopic,
        'TopicComponent': TopicComponent,
        'LearningContent': LearningContent,
        'ChatMessage': ChatMessage
    }

# Test endpoint to check database connection
@app.route('/test-db')
def test_db():
    try:
        # Test database connection by making a simple query
        db.session.execute('SELECT 1')
        return jsonify({'status': 'success', 'message': 'Database connection successful'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# Create database tables if they don't exist
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    # Create upload directory if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)
