from flask import Flask, request, jsonify



app = Flask(__name__)

@app.route('/')
def home():
    return "Hello, this is the Flask server for the chatbot."

@app.route('/chat', methods=['POST'])
def chat():
    messages = request.json['messages']
    user_message = messages[0]['content']
    
    # Process the user_message here and generate a response_message
    response_message = "Hello! I'm a simple Flask chatbot."

    return jsonify({"message": response_message})

if __name__ == '__main__':
    app.run(debug=True)
