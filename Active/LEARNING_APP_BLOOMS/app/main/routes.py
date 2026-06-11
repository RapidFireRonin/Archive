from flask import render_template, current_app
from app.main import bp

@bp.route('/')
@bp.route('/index')
def index():
    """Render the main application page."""
    return render_template('index.html', title='Home')

@bp.route('/topic/<int:topic_id>')
def view_topic(topic_id):
    """Render the page for a specific topic."""
    return render_template('index.html', title='Topic View')

@bp.route('/component/<int:component_id>')
def view_component(component_id):
    """Render the page for a specific component."""
    return render_template('index.html', title='Component View')
