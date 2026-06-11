from datetime import datetime
from app import db

class LearningTopic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    components = db.relationship('TopicComponent', backref='topic', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class TopicComponent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('learning_topic.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    contents = db.relationship('LearningContent', backref='component', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'topic_id': self.topic_id,
            'title': self.title,
            'description': self.description,
            'order': self.order,
            'created_at': self.created_at.isoformat()
        }

class LearningContent(db.Model):
    BLOOM_LEVELS = [
        ('remember', 'Remember'),
        ('understand', 'Understand'),
        ('apply', 'Apply'),
        ('analyze', 'Analyze'),
        ('evaluate', 'Evaluate'),
        ('create', 'Create')
    ]
    
    id = db.Column(db.Integer, primary_key=True)
    component_id = db.Column(db.Integer, db.ForeignKey('topic_component.id'), nullable=False)
    bloom_level = db.Column(db.Enum(*[level[0] for level in BLOOM_LEVELS], name='bloom_levels'), nullable=False)
    content = db.Column(db.JSON, nullable=False)  # Store structured content as JSON
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('component_id', 'bloom_level', name='_component_bloom_uc'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'component_id': self.component_id,
            'bloom_level': self.bloom_level,
            'content': self.content,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class ChatMessage(db.Model):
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
    
    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'is_user': self.is_user,
            'content': self.content,
            'topic_id': self.topic_id,
            'component_id': self.component_id,
            'created_at': self.created_at.isoformat()
        }
