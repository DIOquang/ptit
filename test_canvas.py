import json

with open('/tmp/51_files_extracted.json') as f:
    files = json.load(f)

with open('/tmp/51_edges.json') as f:
    edges = json.load(f)

print(f"Loaded {len(files)} files and {len(edges)} edges.")
