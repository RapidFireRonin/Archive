import os

output_file = r"C:\Users\Garrett\Desktop\HIERARCHY\Projects\Active\Interp\Auto)NL\AutoNL\test_sheet2.txt"

output_dir = os.path.dirname(output_file)
if not os.path.exists(output_dir):
    os.makedirs(output_dir, exist_ok=True)

base, ext = os.path.splitext(output_file)
final_output_file = output_file
counter = 1
while os.path.exists(final_output_file):
    final_output_file = f"{base}_{counter}{ext}"
    counter += 1

song = """
Verse 1:
In the morning light, we rise and shine,
Dancing with dreams, leaving doubts behind.

Chorus:
Oh, the melody of hope fills the air,
Every beat of the heart, a song so rare.

Verse 2:
Through the winding roads of endless days,
We sing our stories in magical ways.

Bridge:
Let the rhythm guide you to a brighter day,
Where all our worries slowly fade away.

Chorus:
Oh, the melody of hope fills the air,
Every beat of the heart, a song so rare.
"""
pass
with open(final_output_file, 'w', encoding='utf-8') as f:
    f.write(song)
