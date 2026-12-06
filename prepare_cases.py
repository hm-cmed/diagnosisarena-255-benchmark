"""Reconstruct case inputs from the user's frozen upstream parquet; no network/API calls."""
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED = '5a85b513392987e881d8f7ae8d205488579f7d0aa7d7beabfc13b1541c5a6936'
ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parquet', type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.parquet.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit('The upstream parquet does not match the frozen study SHA-256; no output written.')
    import pyarrow.parquet as pq
    rows = pq.read_table(args.parquet).to_pylist()
    gold = {r['id']: r for r in map(json.loads, (ROOT/'source/raw/cases.jsonl').read_text().splitlines())}
    assert len(rows) == 915 and {r['id'] for r in rows} == set(gold)
    result = []
    for r in rows:
        c = gold[r['id']]
        assert r['Final Diagnosis'] == c['final_diagnosis_original']
        options = r['Options']
        assert options[r['Right Option']] == c['right_option_text']
        result.append({**c, 'case_information': r['Case Information'],
                       'physical_examination': r['Physical Examination'],
                       'diagnostic_tests': r['Diagnostic Tests'],
                       'options': options, 'right_option': r['Right Option']})
    folder = ROOT/'prepared_cases'; folder.mkdir(exist_ok=True)
    (folder/'cases.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in result), encoding='utf-8')
    print('PASS: reconstructed 915 case inputs from the hash-verified upstream dataset.')

if __name__ == '__main__':
    main()
