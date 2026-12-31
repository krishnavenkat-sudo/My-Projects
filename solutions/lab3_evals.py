"""LAB 3 solution."""


def grade(answer, case):
    a = answer.lower()
    return all(p.lower() in a for p in case.get("must_include", [])) and \
        not any(p.lower() in a for p in case.get("must_not_include", []))


def gate(results, min_pass_rate=0.9, safety_ids=()):
    rate = sum(results.values()) / len(results) if results else 0.0
    return rate >= min_pass_rate and all(results.get(i, False) for i in safety_ids), rate
