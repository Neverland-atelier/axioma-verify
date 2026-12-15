# AXIOMA — Neuro-Symbolic Formal Verification Engine

🌐 **English** | 🇪🇸 **[Leer en Español](README.es.md)**

**Axioma** is a neuro-symbolic static analyzer that formally verifies Python code—specifically targeting subtle logical hallucinations and contract violations introduced by Large Language Models (LLMs). Instead of relying on heuristic linting or random fuzzing, Axioma translates Python Abstract Syntax Trees (AST) into first-order logic constraints and uses Microsoft Research's **Z3 Theorem Prover** to mathematically prove vulnerabilities before runtime.

---

## Why Axioma? (Comparison)

| Capability | Traditional Linters (Pylint/Ruff) | Type Checkers (Mypy) | Unit Testing (Pytest) | **AXIOMA (Z3 SMT)** |
| :--- | :---: | :---: | :---: | :---: |
| Syntax & Style Checks | Yes | Partial | No | Yes |
| Static Type Safety | No | Yes | No | Yes |
| **Mathematical Counterexample Generation** | No | No | Manual | **Automated (SMT)** |
| **Dead / Contradictory Branch Proof (`UNSAT`)** | Basic | No | No | **Formal Proof** |
| **Design-by-Contract (`@ensures`) Verification** | No | No | Runtime Only | **Static Formal Proof** |

---

## Architecture & CEGIS Pipeline

```mermaid
flowchart LR
    A[Python Source / AI Code] --> B[AST Parser & Contract Extractor]
    B --> C[Symbolic Execution Engine]
    C -->|Path Conditions & @ensures| D[Z3 SMT Theorem Prover]
    D -->|SAT: Counterexample Found| E[Formal Vulnerability Certificate]
    D -->|UNSAT: Impossible Path| F[Dead Branch Alert]
    D -->|All Paths Safe| G[✔ Formally Verified]
    E -->|CEGIS Repair Loop| A
```

---

## Quickstart & CLI Modes

```bash
pip install -r requirements.txt

# 1. Run formal verification on vulnerable AI-generated code
PYTHONPATH=src python -m axioma.cli examples/buggy_ai_code.py

# 2. Export machine-readable CEGIS certificate for LLM self-repair pipelines
PYTHONPATH=src python -m axioma.cli examples/buggy_ai_code.py --json

# 3. Verify mathematically patched implementation
PYTHONPATH=src python -m axioma.cli examples/verified_safe_code.py
```

### Sample Output (`examples/buggy_ai_code.py`)
```text
╭────────────────────────────────────────────────────────────────────╮
│ AXIOMA — Neuro-Symbolic Formal Verifier                            │
│ Target: examples/buggy_ai_code.py | Engine: Z3 Theorem Prover      │
╰────────────────────────────────────────────────────────────────────╯
                 Proven Logic & Contract Vulnerabilities
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Function                  ┃ Line ┃ Vulnerability             ┃ Mathematical Counterexample   ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ calculate_risk_ratio      │ 8    │ ZeroDivisionError         │ assets = 101,                 │
│                           │      │ (Proven)                  │ liabilities = 56, buffer = 11 │
│ validate_loan_eligibility │ 15   │ UnreachableBranch         │ status = No valid input       │
│                           │      │ (Proven)                  │ exists                        │
│ apply_discount            │ 24   │ ContractViolation         │ price = 1, coupon = 2         │
│                           │      │ (Proven)                  │                               │
└───────────────────────────┴──────┴───────────────────────────┴───────────────────────────────┘
```

---

## Running the Test Suite
```bash
PYTHONPATH=src pytest -v
```
