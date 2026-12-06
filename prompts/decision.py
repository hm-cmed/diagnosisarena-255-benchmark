"""Frozen Jev A/B/C request builder; no API calls.
Change the model identifier explicitly for a new evaluation.
"""
MODEL = "jev-latest"

def build_request(case, condition, diseases):
    state = (
        f"Case Information:\n{case['case_information']}\n\n"
        f"Physical Examination:\n{case['physical_examination']}\n\n"
        f"Diagnostic Tests:\n{case['diagnostic_tests']}"
    )
    if condition == "A":
        questions = {
            "dx_choice255": {
                "type": "choice",
                "instructions": (
                    "Which of the following diseases is this patient's final "
                    "diagnosis? Choose the single most likely diagnosis."
                ),
                "criteria": {d: d for d in diseases},
            }
        }
    elif condition == "B":
        questions = {
            f"dx_{i:03d}": {
                "type": "noul",
                "instructions": f"Is this patient's final diagnosis {d}?",
            }
            for i, d in enumerate(diseases)
        }
    elif condition == "C":
        opts = case["options"]  # {"A": text, "B": text, "C": text, "D": text}
        questions = {
            "dx_mcq4": {
                "type": "choice",
                "instructions": (
                    "Which of the following is this patient's final diagnosis? "
                    "Choose the single most likely diagnosis."
                ),
                "criteria": {text: text for text in opts.values()},
            }
        }
    else:
        raise ValueError(condition)
    return {"model": MODEL, "state": state, "questions": questions}
