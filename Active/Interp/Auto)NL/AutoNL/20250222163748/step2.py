import os
import hashlib
import datetime
import shutil

working_dir = r"C:\Users\Garrett\Desktop\HIERARCHY\Projects\Active\Interp\Auto)NL\AutoNL"
os.chdir(working_dir)

output_files = ['test_sheet2.txt', 'step1.py']

missing_files = [f for f in output_files if not os.path.exists(os.path.join(working_dir, f))]
if missing_files:
    print(f'Missing files: {missing_files}')
    exit(1)

def sha256_hash(filepath):
    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for block in iter(lambda: f.read(4096), b"" ):
            sha256.update(block)
    return sha256.hexdigest()

hash_dict = {}
for file in output_files:
    file_path = os.path.join(working_dir, file)
    hash_dict[file] = sha256_hash(file_path)

hash_lines = []
for file, filehash in hash_dict.items():
    hash_lines.append(f"{file}: {filehash}")
runhash_content = "\n".join(hash_lines)

runhash_filename = 'runhash.txt'
runhash_path = os.path.join(working_dir, runhash_filename)
base_hash, ext_hash = os.path.splitext(runhash_filename)
counter = 1
final_runhash_path = runhash_path
while os.path.exists(final_runhash_path):
    final_runhash_path = os.path.join(working_dir, f"{base_hash}_{counter}{ext_hash}")
    counter += 1

with open(final_runhash_path, 'w', encoding='utf-8') as f:
    f.write(runhash_content)

files_to_move = output_files + [os.path.basename(final_runhash_path)]

timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
timestamped_folder = os.path.join(working_dir, timestamp)
os.makedirs(timestamped_folder, exist_ok=False)

for file in files_to_move:
    src = os.path.join(working_dir, file)
    dst = os.path.join(timestamped_folder, file)
    shutil.move(src, dst)

moved_runhash = None
for filename in os.listdir(timestamped_folder):
    if filename.startswith('runhash') and filename.endswith('.txt'):
        moved_runhash = os.path.join(timestamped_folder, filename)
        break

if moved_runhash is not None:
    new_hash_path = os.path.join(timestamped_folder, timestamp)
    os.rename(moved_runhash, new_hash_path)

print(f'The folder {timestamp} was saved successfully.')
