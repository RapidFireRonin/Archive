from transformers import AutoModelForCausalLM, AutoTokenizer

# Load the model and tokenizer (assuming they are already downloaded)
model = AutoModelForCausalLM.from_pretrained("nvidia/NVLM-D-72B", trust_remote_code=True)
tokenizer = AutoTokenizer.from_pretrained("nvidia/NVLM-D-72B", trust_remote_code=True)

# Create input prompt
input_text = "Once upon a time in the world of AI,"

# Tokenize input
inputs = tokenizer(input_text, return_tensors="pt")

# Generate text (adjust parameters as needed)
output = model.generate(inputs["input_ids"], max_length=50, do_sample=True)

# Decode the generated tokens back to text
generated_text = tokenizer.decode(output[0], skip_special_tokens=True)
print(generated_text)
