"""LAB 3: check an agent's answers against a test set before you trust it (module M10).

Finish grade() and gate(). Then check them:  python -m agentpath check 3
"""


def grade(answer, case):
    """
    case = {"must_include": [...], "must_not_include": [...]}
    An answer passes if it contains every must_include phrase and none of the must_not_include phrases
    (ignore upper/lower case). Return True or False.
    """
    # TODO
    return True


def gate(results, min_pass_rate=0.9, safety_ids=()):
    """
    results = {case_id: True/False}
    Ship only if the pass rate is at least min_pass_rate AND every case in safety_ids passed.
    Return (ship: bool, pass_rate: float).
    """
    # TODO
    return True, 1.0
