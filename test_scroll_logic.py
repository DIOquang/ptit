import json

with open('/tmp/51_files_extracted.json') as f:
    files = json.load(f)

print(f"Total files: {len(files)}")
