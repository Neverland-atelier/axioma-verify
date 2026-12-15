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


def test_passes_mathematically_safe_code():
    code = """
def safe_division(a: int, b: int) -> float:
    if b > 0:
        return a / b
    return 0.0
"""
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(code)
    assert len(bugs) == 0

