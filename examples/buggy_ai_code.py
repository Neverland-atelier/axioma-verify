def calculate_risk_ratio(assets: int, liabilities: int, buffer: int) -> float:
    # A human or LLM might think adding a buffer prevents division by zero
    if assets > 100:
        adjusted_divisor = (liabilities * 2) - (assets + buffer)
        if buffer > 10:
            return (assets * 100) / adjusted_divisor
    return 0.0


def validate_loan_eligibility(credit_score: int, income: int) -> int:
    # Subtle AI logic hallucination: contradictory nested constraints
    if credit_score >= 700:
        threshold = credit_score - 150
        if threshold < 500:
            # Mathematically impossible branch (UNSAT)
            return income * 5
    return income * 2
