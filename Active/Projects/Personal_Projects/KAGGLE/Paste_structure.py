from openai import OpenAI
import os
import time

# EXACT SNIPPET FROM USER (DON'T STRAY)
client = OpenAI()

completion = client.chat.completions.create(
  model="gpt-4o",
  messages=[
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Hello!"}
  ]
)

print(completion.choices[0].message)

def query_chat_gpt(prompt):
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are an assistant that generates a detailed ASCII tree folder structure for projects. DO NOT OUTPUT ANYTHING BUT THE STRUCTURE, no other text. Use CSV insted of xls."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content.strip()

def get_depth(line):
    # Count how many groups of 4 leading spaces appear
    depth_count = 0
    # We'll continuously remove 4 leading spaces at a time
    # as long as the line starts with 4 spaces.
    while line.startswith('    '):
        depth_count += 1
        line = line[4:]
    return depth_count

def create_structure(root_path, lines):
    raw_lines = [l for l in lines if l.strip()]
    if not raw_lines:
        print("No valid structure provided.")
        return
    
    entries = []
    for raw_line in raw_lines:
        # Replace box-drawing chars with spaces.
        indent_line = (raw_line
                       .replace('│', ' ')
                       .replace('├', ' ')
                       .replace('└', ' ')
                       .replace('─', ' '))

        # Compute depth from indent_line
        depth = get_depth(indent_line)
        
        # Now clean the actual line to extract the entry name (remove all box chars)
        clean_line = (raw_line
                      .replace('│', '')
                      .replace('├', '')
                      .replace('└', '')
                      .replace('─', ''))
        clean_line = clean_line.strip()
        
        if not clean_line:
            continue
        
        parts = clean_line.split('#', 1)
        entry = parts[0].strip()
        if entry:
            entries.append((entry, depth))
    
    if not entries:
        print("No valid entries parsed from the structure.")
        return
    
    root_entry, root_depth = entries[0]
    if not root_entry.endswith('/'):
        root_entry += '/'
    
    project_dir = os.path.join(root_path, f"{root_entry.strip('/')}_{int(time.time())}")
    os.makedirs(project_dir, exist_ok=True)

    dir_stack = [project_dir]
    last_depth = root_depth

    for entry, depth in entries[1:]:
        # Adjust directory stack based on depth
        while depth < last_depth and len(dir_stack) > 1:
            dir_stack.pop()
            last_depth -= 1
        
        if entry.endswith('/'):
            # It's a directory
            dir_path = os.path.join(dir_stack[-1], entry.rstrip('/'))
            os.makedirs(dir_path, exist_ok=True)
            dir_stack.append(dir_path)
            last_depth = depth
        else:
            # It's a file
            file_path = os.path.join(dir_stack[-1], entry)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('')
            last_depth = depth

    print(f"Structure created successfully at: {project_dir}")

if __name__ == "__main__":
    root_path = r"C:\Users\Garrett\Desktop\AUTO_STRUCTURE"
    if not os.path.isdir(root_path):
        print(f"The directory {root_path} does not exist. Please create it or adjust the script.")
        exit(1)
    
    project_description = input("Describe your project: ").strip()
    if not project_description:
        print("No description provided, exiting.")
        exit(0)
    
    folder_structure = query_chat_gpt(
        f"Generate a full ASCII tree folder structure for a project described as:\n\n{project_description}\n\n"
        f"Use a tree-like ASCII structure with directories and files similar to a 'tree' command output."
    )

    print("Generated folder structure:\n")
    print(folder_structure)
    print("\nCreating this structure now...")
    
    lines = folder_structure.split('\n')
    create_structure(root_path, lines)
