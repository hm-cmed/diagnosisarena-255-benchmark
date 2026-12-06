"""Frozen generative prompt builders; no API calls."""

HEADER = (
    "A patient case is given below. Based only on the case, determine the "
    "10 most likely final diagnoses for this patient, chosen from the fixed "
    "list of 255 candidate diseases below. Rank them from most likely "
    "(rank 1) to least likely (rank 10). Use only disease names from the "
    "candidate list, copied exactly as written."
)

FORMAT_INSTRUCTIONS = {
    "D1": (
        "Respond with ONLY a JSON array of exactly 10 strings - the disease "
        "names in ranked order - and nothing else. "
        'Example format: ["Disease name 1", "Disease name 2", ...]'
    ),
    "D2": (
        "Respond with ONLY a JSON array of exactly 10 objects and nothing "
        "else. Each object must have exactly two keys: \"disease\" (a disease "
        "name from the candidate list, copied exactly as written) and "
        "\"probability\" (your estimated probability, a number between 0 and "
        "1, that this disease is the patient's final diagnosis). Order the "
        "array from most likely (rank 1) to least likely (rank 10). "
        'Example format: [{"disease": "Disease name 1", "probability": 0.40}, '
        '{"disease": "Disease name 2", "probability": 0.20}]'
    ),
}

def build_state(case):
    """Identical to the state construction in scripts/run_jev.py."""
    return (
        f"Case Information:\n{case['case_information']}\n\n"
        f"Physical Examination:\n{case['physical_examination']}\n\n"
        f"Diagnostic Tests:\n{case['diagnostic_tests']}"
    )

def disease_list_block(diseases):
    """The 255 diseases, numbered, in frozen order."""
    return "\n".join(f"{i}. {d}" for i, d in enumerate(diseases, 1))

def build_prompt(case, fmt, diseases):
    """The full prompt string for one case. fmt is 'D1' or 'D2'."""
    if fmt not in FORMAT_INSTRUCTIONS:
        raise ValueError(fmt)
    return (
        f"{HEADER}\n\n"
        f"Candidate diseases:\n{disease_list_block(diseases)}\n\n"
        f"Case:\n{build_state(case)}\n\n"
        f"{FORMAT_INSTRUCTIONS[fmt]}"
    )
