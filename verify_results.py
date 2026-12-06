"""Compare reproduced scientific results with the previously audited results."""
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parent

def equal(a, b, where=''):
    if isinstance(a, dict):
        assert set(a) == set(b), where
        for k in a: equal(a[k], b[k], where+'/'+k)
    elif isinstance(a, list):
        assert len(a) == len(b), where
        for i,(x,y) in enumerate(zip(a,b)): equal(x,y,where+'/'+str(i))
    elif isinstance(a, (int,float)) and isinstance(b,(int,float)):
        assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-14), (where,a,b)
    else:
        assert a == b, (where,a,b)

expected = json.loads((ROOT/'audited_results/metrics.json').read_text())
actual = json.loads((ROOT/'audit/metrics.json').read_text())
assert set(actual) == set(expected)
# Token maxima and saved-parser diagnostics depend on deliberately omitted
# operational metadata / duplicate parsed files, not on scientific scoring inputs.
excluded = {'prompt_tokens_max','output_tokens_max','saved_parser_top1_mismatches'}
for arm in expected:
    for key,value in expected[arm].items():
        if key not in excluded:
            assert key in actual[arm], (arm,key)
            equal(value, actual[arm][key], arm+'/'+key)
for name in ['paired.json','calibration_bins.json','extra.json']:
    equal(json.loads((ROOT/'audited_results'/name).read_text()),
          json.loads((ROOT/'audit'/name).read_text()),name)
equal(json.loads((ROOT/'subset_results/KS_subset_complete.json').read_text())['arms'],
      json.loads((ROOT/'subset_recalculated/KS_subset_complete.json').read_text())['arms'],'subset arms')
equal(json.loads((ROOT/'subset_results/KS_subset_complete.json').read_text())['pairs'],
      json.loads((ROOT/'subset_recalculated/KS_subset_complete.json').read_text())['pairs'],'subset pairs')
print('PASS: full-data accuracy/calibration, paired inference, subgroups, condition C, phone summary and all subset tables reproduced.')
