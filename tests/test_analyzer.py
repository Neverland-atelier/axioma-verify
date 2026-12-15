from axioma.analyzer import SymbolicAnalyzer

def test_detects_proven_zero_division():
    code = """
def risky_math(x: int, y: int) -> float:
    if x > 50:
        denom = (y * 2) - x
        return 100 / denom
    return 0.0
"""
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(code)
    assert len(bugs) == 1
    assert bugs[0].bug_type == "ZeroDivisionError (Proven)"
    ce = bugs[0].counterexample
    assert ce["x"] > 50
    assert (ce["y"] * 2) - ce["x"] == 0

def test_detects_unreachable_dead_branch():
    code = """
def contradictory_logic(score: int) -> int:
    if score >= 800:
        adjusted = score - 100
        if adjusted < 650:
            return 1
    return 0
"""
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(code)
    assert len(bugs) == 1
    assert bugs[0].bug_type == "UnreachableBranch (Proven)"

def test_detects_formal_contract_violation():
    code = """
@ensures("result >= 0")
def withdraw(balance: int, amount: int) -> int:
    if balance > 0 and amount > 0:
        return balance - amount
    return 0
"""
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(code)
    assert len(bugs) == 1
    assert bugs[0].bug_type == "ContractViolation (Proven)"
    assert bugs[0].counterexample["balance"] < bugs[0].counterexample["amount"]

def test_verifies_safe_contract_implementation():
    code = """
@ensures("result >= 0")
def safe_withdraw(balance: int, amount: int) -> int:
    if balance > 0 and amount > 0:
        if amount > balance:
            return 0
        return balance - amount
    return 0
"""
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(code)
    assert len(bugs) == 0
