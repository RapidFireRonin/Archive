import os

# Define the directory path
directory = r"C:/Users/Garrett/Desktop/HIERARCHY/Projects/Active/Interp/Auto)NL/AutoNL"

# Attempt to change the working directory
try:
    os.chdir(directory)
except Exception as e:
    print(f'Error changing directory: {e}')
    # If unable to change, continue in the current directory

# Determine an output file name that does not exist
base_filename = 'output.txt'
output_filename = base_filename
counter = 1
while os.path.exists(output_filename):
    output_filename = f'output_{counter}.txt'
    counter += 1

# Write instructions result to the output file
with open(output_filename, 'w') as f:
    f.write('1: 2')

print(f'The file {output_filename} was saved successfully.')
