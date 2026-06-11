from openai import OpenAI

client = OpenAI()

# Create a conversation once to maintain context
conversation = client.conversations.create()
conversation_id = conversation.id

def ask(question):
    response = client.responses.create(
        conversation=conversation_id,
        model="gpt-4.1-nano",
        tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
        input=[{"role": "user", "content": question}]
    )
    print(response.output_text)

# Interactive loop
while True:
    user_input = input("You: ")
    if user_input.lower() in ["exit", "quit"]:
        break
    ask(user_input)
