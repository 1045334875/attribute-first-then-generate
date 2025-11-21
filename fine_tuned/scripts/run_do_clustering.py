#!/usr/bin/env python3
"""Script to run do_clustering on a JSON dataset using a given config.

Supports input files that are either a JSON array or NDJSON (one JSON object per line).

Usage:
  python fine_tuned/scripts/run_do_clustering.py --data path/to/data.json --config path/to/config.json --out clusters_out.json
"""
import json
import argparse
import os
import sys

def load_json_lines_or_array(path):
    with open(path, 'r') as f:
        text = f.read().strip()
        if not text:
            return []
        try:
            obj = json.loads(text)
            # if it's a single object (dict), wrap in list
            if isinstance(obj, dict):
                return [obj]
            elif isinstance(obj, list):
                return obj
        except Exception:
            # try NDJSON: one JSON object per non-empty line
            objs = []
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                objs.append(json.loads(line))
            return objs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True, help='Path to input data JSON (array) or NDJSON (one JSON per line)')
    parser.add_argument('--config', required=True, help='Path to config JSON file')
    parser.add_argument('--use-cache', action='store_true', help='Whether to attempt loading cache inside do_clustering')
    parser.add_argument('--out', default='clustering_output.json', help='Path to output JSON file for clusters')
    args = parser.parse_args()

    # make sure repo root is on sys.path so we can import the module
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

    try:
        from fine_tuned.src.inference.run_fic_model import do_clustering
    except Exception as e:
        print('Failed to import do_clustering:', e)
        sys.exit(1)

    data = load_json_lines_or_array(args.data)
    if not data:
        print('No data instances found in', args.data)

    with open(args.config, 'r') as f:
        config = json.load(f)

    # Prepare all_highlights: use 'set_of_highlights_in_context' if present, else try 'highlights' or fall back to empty list
    all_highlights = []
    for inst in data:
        if isinstance(inst, dict) and 'set_of_highlights_in_context' in inst:
            all_highlights.append(inst.get('set_of_highlights_in_context', []))
        elif isinstance(inst, dict) and 'highlights' in inst:
            all_highlights.append(inst.get('highlights', []))
        else:
            all_highlights.append([])

    print(f'Loaded {len(data)} examples from {args.data}')
    print(f'Config loaded from {args.config}. Calling do_clustering(use_cache={args.use_cache})...')

    all_clusters = do_clustering(args.use_cache, data, all_highlights, config)

    # Map clusters back to unique ids if available
    output = []
    for idx, clusters in enumerate(all_clusters):
        uid = None
        if idx < len(data) and isinstance(data[idx], dict):
            uid = data[idx].get('unique_id') or data[idx].get('topic')
        output.append({'index': idx, 'unique_id': uid, 'clusters': clusters})

    with open(args.out, 'w') as f:
        json.dump(output, f, indent=2)

    print(f'Wrote {len(output)} cluster entries to {args.out}')

if __name__ == '__main__':
    main()
