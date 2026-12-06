# Prompt construction

`decision.py` preserves the original Jev A/B/C request builder. `generative.py`
preserves the shared D1/D2 prompt strings and construction functions. Both are
offline functions: they do not call a model. Supply case narrative fields obtained
from the upstream dataset using `prepare_cases.py`.

Choice asks for one most likely final diagnosis over all 255 categories. Noul asks
one yes/no question per category. The hosted and local Clef Noul arms used batches
of 64/64/64/63, and Liquid Noul used 128/127, in frozen order; other retained Noul
arms used a single 255-question request. Provider-specific transport adapters are
not included. The recorded model identifiers and principal settings are in
[`docs/model_configurations.csv`](../docs/model_configurations.csv). These builders alone do not reproduce every provider's execution
environment. See the manuscript and its Multimedia Appendix 1 for model identifiers,
quantization, token limits and serving settings. Hosted versions can change.
