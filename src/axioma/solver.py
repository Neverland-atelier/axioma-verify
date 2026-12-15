from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional
import z3

@dataclass
class VerificationBug:
    function_name: str
    line_number: int
    bug_type: str
    description: str
    counterexample: Dict[str, Any]
    suggested_fix: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class SymbolicSolver:
    """Translates symbolic expressions into Z3 constraints with proof obligation isolation."""

    def __init__(self) -> None:
        self.solver = z3.Solver()
        self.variables: Dict[str, z3.ArithRef] = {}

    def declare_int(self, name: str) -> z3.ArithRef:
        if name not in self.variables:
            self.variables[name] = z3.Int(name)
        return self.variables[name]

    def _extract_full_state(self, env: Optional[Dict[str, z3.ArithRef]] = None) -> Dict[str, Any]:
        model = self.solver.model()
        state: Dict[str, Any] = {}
        for name, var in self.variables.items():
            val = model[var]
            state[name] = val.as_long() if val is not None else 0
        if env:
            for local_name, expr in env.items():
                if local_name not in state and local_name != "result":
                    evaluated = model.eval(expr, model_completion=True)
                    if z3.is_int_value(evaluated):
                        state[local_name] = evaluated.as_long()
        return state

    def _simplify_violation_guard(
        self,
        path_conditions: List[z3.BoolRef],
        violation_cond: z3.BoolRef,
        fallback_code: str,
    ) -> str:
        """Uses Z3 context-solver-simplify tactic to derive clean, division-free Python guards."""
        goal = z3.Goal()
        for c in path_conditions:
            goal.add(c)
        goal.add(violation_cond)
        simplified = z3.Tactic("ctx-solver-simplify")(goal).as_expr()
        # Extract atomic clauses not already implied by path_conditions
        clauses = simplified.children() if z3.is_and(simplified) else [simplified]
        novel = [
            str(cl).replace("Not(", "not (")
            for cl in clauses
            if not z3.is_true(cl) and "/" not in str(cl)
        ]
        if len(novel) == 1:
            return f"if {novel[0]}:\n    return 0"
        return fallback_code

    def check_branch_feasibility(
        self,
        function_name: str,
        line_number: int,
        path_conditions: List[z3.BoolRef],
    ) -> Optional[VerificationBug]:
        self.solver.push()
        for cond in path_conditions:
            self.solver.add(cond)
        result = self.solver.check()
        self.solver.pop()

        if result == z3.unsat:
            return VerificationBug(
                function_name=function_name,
                line_number=line_number,
                bug_type="UnreachableBranch (Proven)",
                description="Path conditions are mathematically contradictory (UNSAT).",
                counterexample={"status": "No valid input exists"},
                suggested_fix="# Remove dead conditional branch; path constraints are mutually exclusive (UNSAT).",
            )
        return None

    def check_zero_division(
        self,
        function_name: str,
        line_number: int,
        path_conditions: List[z3.BoolRef],
        divisor_expr: z3.ArithRef,
        divisor_code: str = "divisor",
        env: Optional[Dict[str, z3.ArithRef]] = None,
    ) -> Optional[VerificationBug]:
        self.solver.push()
        for cond in path_conditions:
            self.solver.add(cond)
        self.solver.add(divisor_expr == 0)

        if self.solver.check() == z3.sat:
            ce = self._extract_full_state(env)
            self.solver.pop()
            return VerificationBug(
                function_name=function_name,
                line_number=line_number,
                bug_type="ZeroDivisionError (Proven)",
                description=f"Input state forces `{divisor_code} == 0` at line {line_number}.",
                counterexample=ce,
                suggested_fix=f"if {divisor_code} == 0:\n    return 0",
            )
        self.solver.pop()
        return None

    def check_postcondition(
        self,
        function_name: str,
        line_number: int,
        path_conditions: List[z3.BoolRef],
        safety_assumptions: List[z3.BoolRef],
        postcondition: z3.BoolRef,
        contract_str: str,
        return_code: str = "result",
        env: Optional[Dict[str, z3.ArithRef]] = None,
    ) -> Optional[VerificationBug]:
        """Isolates postcondition proof from prior division-by-zero states and simplifies the guard."""
        self.solver.push()
        for cond in path_conditions:
            self.solver.add(cond)
        for safe_cond in safety_assumptions:
            self.solver.add(safe_cond)
        violation = z3.Not(postcondition)
        self.solver.add(violation)

        if self.solver.check() == z3.sat:
            ce = self._extract_full_state(env)
            self.solver.pop()
            guard_expr = contract_str.replace("result", f"({return_code})")
            fallback = f"if not ({guard_expr}):\n    return 0"
            clean_fix = self._simplify_violation_guard(
                path_conditions + safety_assumptions, violation, fallback
            )
            return VerificationBug(
                function_name=function_name,
                line_number=line_number,
                bug_type="ContractViolation (Proven)",
                description=f"Return expression `{return_code}` violates `@ensures(\"{contract_str}\")`.",
                counterexample=ce,
                suggested_fix=clean_fix,
            )
        self.solver.pop()
        return None
