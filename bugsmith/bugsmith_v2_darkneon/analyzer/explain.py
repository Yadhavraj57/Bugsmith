def explain_failure(f):
    lr = f.get("call_longrepr", "")
    lines = lr.splitlines()
    clue = next(
        (ln for ln in lines[::-1] if "AssertionError" in ln or "Traceback" in ln or "Error" in ln),
        lines[-1] if lines else ""
    )
    return {
        "title": f"Test failed: {f['nodeid']}",
        "why": "A unit test failed during execution. This proves a real runtime bug.",
        "clue": clue,
        "next_steps": [
            "Open the test to see expected vs actual values.",
            "Reproduce locally with the command shown below.",
            "Add input validation or fix logic where the stack trace points."
        ]
    }


def suggest_fix(issue):
    msg = issue.get("msg") or issue.get("issue", "")
    if "Incompatible" in msg:
        hint = "Consider adding type hints and fixing incompatible return types."
    elif issue.get("test_id"):
        hint = "Avoid using insecure functions; prefer safe library calls."
    else:
        hint = "Address the failing assertion or guard against None/empty values."

    return {
        "patch_hint": hint,
        "risk": "Low if scoped to one function; run tests after the change."
    }
