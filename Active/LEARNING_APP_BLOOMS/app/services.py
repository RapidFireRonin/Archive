import os
import json
import openai
from config import Config

# Configure OpenAI API key
openai.api_key = Config.OPENAI_API_KEY

def get_ai_response(user_input, previous_response_id=None, instructions=None):
    """
    Get a response from OpenAI's Chat Completions API.
    
    Args:
        user_input (str): The user's input message
        previous_response_id (str, optional): Not used in this version, kept for compatibility
        instructions (str, optional): Instructions for the AI's behavior
        
    Returns:
        dict: The response object with text_output and id
    """
    try:
        messages = [{"role": "system", "content": instructions or "You are a helpful assistant."}]
        if previous_response_id:
            # In the older API, we can't directly reference previous responses by ID
            # So we'll just include the conversation history in the messages
            pass
            
        messages.append({"role": "user", "content": user_input})
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",  # Using a more widely available model
            messages=messages,
            temperature=0.7,
            max_tokens=1500
        )
        
        # Format response to match expected structure
        return type('obj', (object,), {
            'text_output': response.choices[0].message['content'],
            'id': response.id
        })
    except Exception as e:
        print(f"Error in get_ai_response: {str(e)}")
        raise

def generate_learning_content(topic, component, bloom_level):
    """
    Generate learning content for a specific Bloom's level.
    
    Args:
        topic (str): The learning topic
        component (str): The topic component
        bloom_level (str): The Bloom's taxonomy level
        
    Returns:
        dict: Structured learning content
    """
    bloom_instructions = {
        'remember': "Generate a list of key terms and definitions for the given topic and component. "
                  "Format the response as a valid JSON array of objects with 'term' and 'definition' keys.",
        'understand': "Create explanations and examples that help understand the key concepts. "
                     "Include analogies and comparisons. Format as a valid JSON object.",
        'apply': "Provide practical exercises or problems that apply the concepts. "
                "Include step-by-step solutions. Format as a valid JSON object.",
        'analyze': "Create analysis questions that break down the topic into components. "
                  "Format as a valid JSON object with questions and expected analysis points.",
        'evaluate': "Develop evaluation criteria and scenarios for the topic. "
                   "Include rubrics or guidelines. Format as a valid JSON object.",
        'create': "Design a project or task that requires creating something new based on the topic. "
                 "Include requirements and success criteria. Format as a valid JSON object."
    }
    
    system_prompt = f"""You are an expert educator creating learning materials. 
    Topic: {topic}
    Component: {component}
    Bloom's Level: {bloom_level}
    
    {bloom_instructions.get(bloom_level, '')}
    
    IMPORTANT: Your response must be a valid JSON object that can be parsed by Python's json.loads().
    """
    
    try:
        # Use the ChatCompletion API directly for better control
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt}
            ],
            temperature=0.7,
            max_tokens=1500
        )
        
        # Get the response content
        content = response.choices[0].message['content']
        
        # Clean up the response (remove markdown code blocks if present)
        if '```json' in content:
            content = content.split('```json')[1].split('```')[0].strip()
        elif '```' in content:
            content = content.split('```')[1].split('```')[0].strip()
            
        # Parse the JSON response
        return json.loads(content)
        
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON response: {content}")
        return {"error": "Failed to generate valid content", "raw_response": content}
    except Exception as e:
        print(f"Error in generate_learning_content: {str(e)}")
        return {"error": str(e)}

def get_chat_response(message, conversation_history=None, context=None):
    """
    Get a conversational response from the AI tutor with optional component suggestions.
    
    Args:
        message (str): The user's message
        conversation_history (list, optional): Previous messages in the conversation
        context (dict, optional): Additional context including current topic/component
        
    Returns:
        dict: The AI's response, response ID, and optional suggestions
    """
    try:
        # Get context or use defaults
        context = context or {}
        current_topic = context.get('current_topic')
        current_component = context.get('current_component')
        bloom_level = context.get('bloom_level', 'remember')
        
        # Build system message with context
        system_message = (
            "You are an AI tutor that helps students learn using Bloom's Taxonomy. "
            "Your goal is to guide the learning process and help break down complex topics into manageable components.\n\n"
            "Guidelines:\n"
            "1. If the user wants to learn something new, help identify key components or sub-topics.\n"
            "2. When appropriate, suggest specific learning components that could help structure their learning.\n"
            "3. For complex topics, break them down into smaller, more manageable parts.\n"
            "4. Adapt your teaching style based on the Bloom's Taxonomy level (remember, understand, apply, analyze, evaluate, create).\n"
        )
        
        if current_topic:
            system_message += f"\nCurrent Topic: {current_topic}"
        if current_component:
            system_message += f"\nCurrent Component: {current_component}"
        if bloom_level:
            system_message += f"\nCurrent Bloom's Level: {bloom_level.capitalize()}"
        
        # Build conversation history for context
        messages = [{"role": "system", "content": system_message}]
        
        if conversation_history:
            for msg in conversation_history[-10:]:  # Limit history to last 10 messages
                role = "user" if getattr(msg, 'is_user', False) else "assistant"
                messages.append({"role": role, "content": msg.content})
        
        # Add the current message
        messages.append({"role": "user", "content": message})
        
        # Get response from OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        # Extract the response text and ID
        response_text = response.choices[0].message['content']
        response_id = response.id
        
        # Prepare response
        result = {
            'text': response_text,
            'response_id': response_id
        }
        
        # Check if we should suggest components
        should_suggest_components = (
            not current_component and  # No current component selected
            not any(m.get('role') == 'assistant' and 'suggested_components' in m.get('content', '') 
                   for m in messages)  # No recent component suggestions
        )
        
        if should_suggest_components:
            # Ask the AI to suggest components for this topic
            component_prompt = (
                f"Based on the following conversation, suggest 3-5 key components or sub-topics "
                f"that would help structure learning about '{current_topic or 'the topic'}'. "
                f"Return ONLY a JSON array of component names, no other text. Example: [\"Component 1\", \"Component 2\"]"
            )
            
            component_messages = messages + [
                {"role": "assistant", "content": response_text},
                {"role": "user", "content": component_prompt}
            ]
            
            try:
                component_response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=component_messages,
                    temperature=0.3,  # Lower temperature for more focused suggestions
                    max_tokens=200
                )
                
                # Try to parse the component suggestions
                component_text = component_response.choices[0].message['content'].strip()
                if component_text.startswith('[') and component_text.endswith(']'):
                    suggested_components = json.loads(component_text)
                    if isinstance(suggested_components, list) and len(suggested_components) > 0:
                        result['suggested_components'] = suggested_components
                        
            except (json.JSONDecodeError, Exception) as e:
                print(f"Error parsing component suggestions: {str(e)}")
        
        return result
        
    except Exception as e:
        print(f"Error in get_chat_response: {str(e)}")
        return {
            'text': "I'm sorry, I encountered an error processing your request. Please try again.",
            'response_id': str(uuid.uuid4())
        }
