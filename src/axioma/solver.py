from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import z3


@dataclass
class VerificationBug:
    function_name: str
    line_number: int
    bug_type: str
    description: str
    counterexample: Dict[str, Any]


class SymbolicSolver:
    """Translates symbolic expressions into Z3 constraints to prove bugs."""

    def __init__(self) -> None:
        self.solver = z3.Solver()
        self.variables: Dict[str, z3.ArithRef] = {}

    def declare_int(self, name: str) -> z3.ArithRef:
        if name not in self.variables:
            self.variables[name] = z3.Int(name)
        return self.variables[name]

    def check_branch_feasibility(
        self,
        function_name: str,
        line_number: int,
        path_conditions: List[z3.BoolRef],
    ) -> Optional[VerificationBug]:
        """Proves if a conditional branch is mathematically unreachable (dead code)."""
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
            )
        return None

    def check_zero_division(
        self,
        function_name: str,
        line_number: int,
        path_conditions: List[z3.BoolRef],
        divisor_expr: z3.ArithRef,
    ) -> Optional[VerificationBug]:
        """Checks if divisor_expr can equal zero under current path conditions."""
        self.solver.push()
        for cond in path_conditions:
            self.solver.add(cond)
        self.solver.add(divisor_expr == 0)

        if self.solver.check() == z3.sat:
            model = self.solver.model()
            counterexample = {
                name: model[var].as_long()
                for name, var in self.variables.items()
                if model[var] is not None
            }
            self.solver.pop()
            return VerificationBug(
                function_name=function_name,
                line_number=line_number,
                bug_type="ZeroDivisionError (Proven)",
                description="Mathematical proof found an input state causing division by zero.",
                counterexample=counterexample,
            )

        self.solver.pop()
        return None
