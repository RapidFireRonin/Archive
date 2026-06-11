import subprocess

# Paths to your Python scripts
flask_server_script = r"C:\Users\Garrett\Desktop\Projects\Personal_Projects\Flask_server.py"
client_script = r"C:\Users\Garrett\Desktop\Projects\Personal_Projects\client.py"

# Command to run the Flask server script
flask_command = f'python {flask_server_script}'

# Command to run the client script
client_command = f'python {client_script}'

# Run the Flask server script in a new command prompt window
subprocess.Popen(['start', 'cmd', '/k', flask_command], shell=True)

# Run the client script in another new command prompt window
subprocess.Popen(['start', 'cmd', '/k', client_command], shell=True)
