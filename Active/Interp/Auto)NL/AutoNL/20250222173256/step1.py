import os
import subprocess
import sys
import time

# Define the working directory and paths
working_dir = r'C:/Users/Garrett/Desktop/HIERARCHY/Projects/Active/Interp/Auto)NL/AutoNL'

# Change to the working directory
os.chdir(working_dir)

# Define the browser script path
browser_script = os.path.join(working_dir, 'browser.py')

# Define the browser task instructions
browser_task = "Go to wikipedia.com, click on the search bar, type in 'indiana jones', press enter, and get the first paragraph."

# Run the browser.py script with the browser task instructions as argument
try:
    result = subprocess.run([sys.executable, browser_script, browser_task], capture_output=True, text=True, check=True)
    output_text = result.stdout.strip()
except subprocess.CalledProcessError as e:
    output_text = f'Error executing browser task: {e}'

# Define the output file path
output_file = os.path.join(working_dir, 'test_sheet2.txt')

# Check if the output file already exists; if so, generate a new filename to avoid overwriting
if os.path.exists(output_file):
    base, ext = os.path.splitext(output_file)
    timestamp = time.strftime('%Y%m%d%H%M%S')
    output_file = f"{base}_{timestamp}{ext}"

# Write the output text to the output file
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(output_text)
