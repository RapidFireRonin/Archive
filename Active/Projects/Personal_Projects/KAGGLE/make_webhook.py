import logging
import requests
from database import session_scope, Content

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Handlers and formatters (assuming they're already set up)

def trigger_make_webhook(content_ids):
    if isinstance(content_ids, int):
        content_ids = [content_ids]  # Wrap single ID in a list

    logger.info(f"Received content IDs for webhook: {content_ids}")

    try:
        with session_scope() as session:
            contents = session.query(Content).filter(Content.id.in_(content_ids)).all()
            logger.debug(f"Fetched {len(contents)} content items from the database.")

            for content in contents:
                data = {
                    'id': content.id,
                    'body': content.body,
                    'status': content.status,
                    'scheduled_date': content.scheduled_date.isoformat() if content.scheduled_date else None,
                    'assigned_to': content.assigned_to,
                }

                webhook_url = 'https://hook.us1.make.com/yajkzf9u2ra40ert5062rcvu09gqx222'
                logger.debug(f"Preparing to send webhook for content ID {content.id}: {data}")

                try:
                    response = requests.post(webhook_url, json=data)
                    response.raise_for_status()
                    logger.info(f"Webhook successfully triggered for content ID {content.id}.")
                except requests.exceptions.RequestException as e:
                    logger.error(f"Error triggering webhook for content ID {content.id}: {e}")
                    raise  # Re-raise the exception to be caught by the calling function

    except Exception as e:
        logger.error(f"Error in trigger_make_webhook: {e}")
        raise  # Re-raise the exception to be handled by the caller
