import json
import html

with open('/tmp/51_files_cleaned_study.json', 'r', encoding='utf-8') as f:
    files = json.load(f)

print(f"Loaded {len(files)} clean study files.")
