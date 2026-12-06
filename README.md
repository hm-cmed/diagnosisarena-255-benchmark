# DiagnosisArena-255 benchmark resource

Version **1.0.1**, released **6 December 2026**.

Research materials for *Decision Models Versus Generative Large Language Models
for Differential Diagnosis Over a Fixed 255-Category List: Paired Benchmark Evaluation*,
by Hiroshi Mihara, Masayuki Koyama and Kiyoshi Shikino. The manuscript is being
prepared for submission to JMIR AI; this repository is not a published journal article.

This resource defines the exact candidate list and mapping used to compare
**11 decision models** (Choice and Noul) and **8 generative models**, comprising
**33 full-dataset arms** on the same **915 cases**. A separate Jev four-choice
reference condition C and the available parsed 50-case smartphone pilot are also included.

## Start here

| Resource | Contents |
|---|---|
| [Categories](data/categories.csv) | 255 fixed options: 227 observed gold categories and 28 distractor-only options |
| [Mapping v1](source/raw/mapping_table.csv) | 910 original diagnosis strings and their frozen category assignments |
| [Cases and subset flags](data/cases.csv) | 915 case IDs, reference categories and post hoc S1/S2 inclusion |
| [Prompts](prompts/) | Original prompt-building functions without API calls |
| [Model configurations](docs/model_configurations.csv) | Recorded model identifiers and principal execution settings |
| [Retained scoring inputs](source/raw/) | Model probabilities and generative response text, with operational metadata removed |
| [Full-data results](audited_results/) | Accuracy, calibration, paired comparisons and descriptive checks |
| [Subset results](subset_results/) | All 33 arms on 915, 882 and 864 cases |
| [Data dictionary](docs/DATA_DICTIONARY.md) | Field definitions, tie rules and source provenance |

## Reproduce the saved-response results

Python 3.12 was used. Install dependencies in an isolated environment, then run:

```sh
python -m pip install -r requirements.txt
python verify_release.py
python recalculate.py
python rescore_subsets.py
python verify_results.py
```

These commands use the retained responses and make **no model or API calls**.
`recalculate.py` writes `audit/`; `rescore_subsets.py` writes `subset_recalculated/`
and verifies all 99 arm/set rows and 15 paired comparisons against the released
results. Reproduction is a check of existing analyses, not a new model evaluation.

Clinical case narratives are obtained from the original
[DiagnosisArena dataset](https://huggingface.co/datasets/shzyk/DiagnosisArena).
To reconstruct study inputs, obtain its `data/test-00000-of-00001.parquet`, then run
`python -m pip install pyarrow` and
`python prepare_cases.py --parquet PATH_TO_PARQUET`.
This checks the frozen file hash and joins by case ID; it makes no network calls.
The manuscript and its Multimedia Appendix 1 specify the execution environments.

## Interpretation and limitations

This is an **outcome-informed benchmark mapping**, not a validated clinical ontology
or a diagnostic service. A match to a coarse category does not establish recognition
of the original disease. The categories were constructed from evaluation diagnoses,
include catch-all groups, have heterogeneous granularity, and offer no abstention.

HM drafted mapping v1. KS reviewed all 910 assignments twice; MK reviewed 129.
There was no complete independent dual review of all assignments. With both
reviewers' concurrence, the investigators decided not to construct mapping v2
within the chosen 255-category design. S1/S2 are **post hoc case-exclusion analyses**
using unchanged labels and outputs. They do not validate the ontology.
The five comparison directions persisted, but some close rankings changed; Top-1
changes reached +2.0 percentage points in S2. Private reviewer worksheets are not included.

The original registration and amendments are available at
[OSF, DOI 10.17605/OSF.IO/E4VGS](https://doi.org/10.17605/OSF.IO/E4VGS).
Jev A-C preceded registration; the study was not wholly prospectively registered.
Amendment 13 was posted on 6 December 2026. Its statements of a maximum 1.5-point
change, unchanged rank order and completed independent dual validation do not
match the final all-arm audit and review coverage. The limitations and numerical
tables in this release explicitly report the final findings; this repository does
not alter the OSF record.

Condition C exact accuracy is reproducible (555/915). The historical coarse result
(738/915) cannot be reproduced because its original distractor mapping was lost;
the separately supplied reconstruction produces 779/915. Neither coarse result
establishes clinical equivalence. Smartphone source response texts were unavailable;
only its preserved parsed pilot records are included. Each arm has one retained run.
Hosted model versions may drift. Clinical utility, patient outcomes and the
acceptability of lower accuracy for lower API expenditure were not established.
API estimates are not invoice-verified or full deployment costs. This release does
not include the earlier internal hardware-cost scenarios or unpublished drafts.

## Versioning, attribution and reuse

Mapping **v1** is the study's diagnostic mapping version; release **v1.0.1** is this
repository's packaging version. They are distinct. Cite the pinned release and
the original DiagnosisArena paper; use [CITATION.cff](CITATION.cff) for authorship.
The [MIT license](LICENSE) and [source notices](THIRD_PARTY_NOTICES.md) explain scope.
No dataset DOI has been assigned to this repository; the OSF DOI identifies the
registration. File-level SHA-256 hashes are in `MANIFEST.json`.
