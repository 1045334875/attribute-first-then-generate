#!/usr/bin/env python3
"""Run clustering on two JSON files (data + highlights) using do_clustering with no config.

This script is flexible: it accepts two JSON inputs (each can be a JSON array or NDJSON).
- One input should contain the "data" instances (each instance typically has 'unique_id' and 'documents').
- The other input should contain highlights (either per-instance lists, or a mapping unique_id -> highlights).

If one of the files already contains 'set_of_highlights_in_context' inside each instance, that file is used as the data file and its highlights are taken from that field.

Output: JSON file with per-instance clusters.

Usage:
  python fine_tuned/scripts/run_clustering_two_files.py --file1 data.json --file2 highlights.json --out clusters.json
"""
import argparse
import json
import os
import sys

def load_json_lines_or_array(path):
    with open(path, 'r') as f:
        text = f.read().strip()
        if not text:
            return []
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                # keep dict as-is (could be mapping unique_id->highlights)
                return obj
            return obj
        except Exception:
            objs = []
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                objs.append(json.loads(line))
            return objs

def detect_data_and_highlights(obj1, obj2):
    """Return (data_list, all_highlights_list).

    all_highlights_list is a list of highlights per instance (same order as data_list).
    """
    # If one is a list of dicts with 'documents' or 'unique_id', treat as data
    def looks_like_data(o):
        return isinstance(o, list) and o and isinstance(o[0], dict) and ('documents' in o[0] or 'unique_id' in o[0])

    # If one is dict mapping uid->highlights
    def looks_like_uid_map(o):
        return isinstance(o, dict)

    # If obj1 contains instances with set_of_highlights_in_context, use it directly
    if isinstance(obj1, list) and obj1 and isinstance(obj1[0], dict) and 'set_of_highlights_in_context' in obj1[0]:
        data = obj1
        all_highlights = [inst.get('set_of_highlights_in_context', []) for inst in data]
        return data, all_highlights

    if isinstance(obj2, list) and obj2 and isinstance(obj2[0], dict) and 'set_of_highlights_in_context' in obj2[0]:
        data = obj2
        all_highlights = [inst.get('set_of_highlights_in_context', []) for inst in data]
        return data, all_highlights

    # If one looks like data (has documents/unique_id), pick it as data
    if looks_like_data(obj1):
        data = obj1
        other = obj2
    elif looks_like_data(obj2):
        data = obj2
        other = obj1
    else:
        # fallback: if both are lists of dicts, pick obj1 as data
        if isinstance(obj1, list) and isinstance(obj2, list):
            data = obj1
            other = obj2
        else:
            raise ValueError('Could not detect which input is data. Please supply one file with instances containing \"documents\" or \"unique_id\".')

    # Build all_highlights from 'other'
    all_highlights = []
    if isinstance(other, dict):
        # mapping unique_id -> highlights
        uid_to_highlights = other
        for inst in data:
            uid = inst.get('unique_id') or inst.get('topic')
            all_highlights.append(uid_to_highlights.get(uid, []))
    elif isinstance(other, list):
        # If lengths match and each element is a list -> assume per-index highlights
        if len(other) == len(data) and all(isinstance(x, list) for x in other):
            all_highlights = other
        else:
            # try to match by unique_id if other is list of dicts with unique_id->highlights
            if all(isinstance(x, dict) and ('unique_id' in x or 'highlights' in x or 'set_of_highlights_in_context' in x) for x in other):
                # map by unique_id when possible
                other_map = {}
                for x in other:
                    uid = x.get('unique_id') or x.get('topic')
                    if uid:
                        # highlights could be in different keys
                        highlights = x.get('set_of_highlights_in_context') or x.get('highlights') or x.get('final_output') or []
                        other_map[uid] = highlights
                for inst in data:
                    uid = inst.get('unique_id') or inst.get('topic')
                    all_highlights.append(other_map.get(uid, []))
            else:
                # last resort: empty highlights for each instance
                all_highlights = [[] for _ in data]
    else:
        all_highlights = [[] for _ in data]

    return data, all_highlights

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--file1', default="/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/MDS/clustering/results.json")
    parser.add_argument('--file2', default="/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/MDS/clustering/pipeline_format_results.json")
    parser.add_argument('--out', default='clusters_two_files.json')
    args = parser.parse_args()

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    # Add possible locations that contain a top-level `src` package to sys.path
    cand_paths = [
        repo_root,
        os.path.join(repo_root, 'fine_tuned'),
        os.path.join(repo_root, 'src')
    ]
    for p in cand_paths:
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)

    try:
        # import the fine_tuned implementation which itself expects a `src` package
        from fine_tuned.src.inference.run_fic_model import do_clustering
    except Exception as e:
        print('Failed to import do_clustering:', e)
        print('Checked sys.path entries (first 10):')
        for i,entry in enumerate(sys.path[:10]):
            print(i, entry)
        sys.exit(1)

    obj1 = load_json_lines_or_array(args.file1)
    obj2 = load_json_lines_or_array(args.file2)

    data, all_highlights = detect_data_and_highlights(obj1, obj2)

    print(f'Loaded {len(data)} data instances; preparing to cluster using gold grouping (config=None)...')

    clusters = do_clustering(use_cache=False, data=data, all_highlights=all_highlights, config=None)

    out = []
    for i, cl in enumerate(clusters):
        uid = None
        if i < len(data) and isinstance(data[i], dict):
            uid = data[i].get('unique_id') or data[i].get('topic')
        out.append({'index': i, 'unique_id': uid, 'clusters': cl})

    with open(args.out, 'w') as f:
        json.dump(out, f, indent=2)

    print(f'Wrote {len(out)} cluster entries to {args.out}')

if __name__ == '__main__':
    main()
