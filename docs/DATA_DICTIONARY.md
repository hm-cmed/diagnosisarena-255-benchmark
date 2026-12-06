# Data dictionary

- `data/categories.csv`: `category_id` is a stable zero-based identifier; `display_order`
  is one-based and preserves the frozen list. `gold_case_count` is the number of
  the 915 cases assigned to this category. `distractor_only=1` identifies 28 options
  without gold cases. `catch_all=1` follows the original analysis rule.
- `source/raw/disease_list_255.json`: authoritative original list, including metadata.
- `source/raw/mapping_table.csv`: 910 unique original diagnoses, frequencies,
  intermediate `pass1_category`, and authoritative `final_category` under mapping v1.
- `data/cases.csv`: case IDs from DiagnosisArena, original diagnoses, mapped gold
  categories and S1/S2 inclusion flags (1 retained, 0 excluded).
- `KS_subset_case_masks.csv`: same S1/S2 flags in the exact input format of the scorer.
  S1 includes 882 cases; S2 includes 864. These are post hoc exclusions based on KS's
  second review, not alternative mappings or evidence of clinical label validity.
- `source/raw/cases.jsonl`: minimal gold-label records consumed by the scorer.
  `right_option_text` is used only for original four-choice condition C.
- `source/raw/pilot_A.jsonl`, `pilot_B.jsonl`: retained full 915-case Jev outputs;
  the historical filenames do not imply a 50-case subset.
- `source/raw/E_*.jsonl`: decision-model probabilities or per-category yes/no scores.
  Noul index `dx_000` corresponds to category ID 0. Choice probability keys are
  exact category strings. The allowlisted scoring fields preserve their values.
- `source/raw/D_*.jsonl`: generative `response_text` preserved verbatim, except the
  separately named phone `_parsed` file, which contains the available parsed pilot
  records only. Invalid names remain invalid; positions and parsing failures are
  not repaired. Superseded failed attempts may precede a retained successful record.
- `arm_labels.json`: identifiers and display labels for the 33 full-dataset arms.
- `audited_results/`: previously audited numerical outputs. `metrics.json` includes
  multiple tie rules; manuscript descriptive Jev A/B values use midranks, whereas
  all five paired comparisons use list-order correctness. Other decision arms use
  list order, generative arms use returned order.
- `subset_results/`: 99 arm/set rows (33 arms x 3 sets) and 15 paired comparisons
  (5 comparisons x 3 sets), with the same fixed outputs and mapping v1.
- `docs/output_provenance.json`: original source-record hashes and publication
  transformations. `MANIFEST.json` hashes the actual public files.
