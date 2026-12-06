"""Check public-file integrity and the frozen benchmark definition, without model calls."""
from pathlib import Path
import collections
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT/'MANIFEST.json').read_text())
for item in manifest['files']:
    path = ROOT/item['path']
    assert path.is_file(), item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']
categories = list(csv.DictReader((ROOT/'data/categories.csv').open(encoding='utf-8')))
cases = list(csv.DictReader((ROOT/'data/cases.csv').open(encoding='utf-8')))
mapping = list(csv.DictReader((ROOT/'source/raw/mapping_table.csv').open(encoding='utf-8-sig')))
assert len(categories) == 255 and len({r['category_name'] for r in categories}) == 255
assert [int(r['category_id']) for r in categories] == list(range(255))
assert sum(int(r['distractor_only']) for r in categories) == 28
assert len(cases) == 915 and len({r['case_id'] for r in cases}) == 915
assert len(mapping) == len({r['original_diagnosis'] for r in mapping}) == 910
assert sum(int(r['n_cases']) for r in mapping) == 915
assert sum(int(r['include_S1']) for r in cases) == 882
assert sum(int(r['include_S2']) for r in cases) == 864
assert all(int(r['include_S2']) <= int(r['include_S1']) for r in cases)
lookup = {r['original_diagnosis']: r['final_category'] for r in mapping}
count = collections.Counter(r['gold_category'] for r in cases)
for r in cases:
    assert lookup[r['original_diagnosis']] == r['gold_category']
    assert categories[int(r['gold_category_id'])]['category_name'] == r['gold_category']
for r in categories:
    assert count[r['category_name']] == int(r['gold_case_count'])
assert sum(count[r['category_name']] for r in categories if r['catch_all'] == '1') == 387
print(f'PASS: {len(manifest["files"])} file hashes; 255 categories, 910 mappings, 915 cases, S1=882, S2=864.')
