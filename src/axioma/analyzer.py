import ast
from typing import Dict, List, Optional
import z3
from axioma.solver import SymbolicSolver, VerificationBug


class SymbolicAnalyzer(ast.NodeVisitor):
    """Walks Python ASTs and builds symbolic execution paths."""

    def __init__(self) -> None:
        self.bugs: List[VerificationBug] = []
        self.symbolic_solver = SymbolicSolver()
        self.env: Dict[str, z3.ArithRef] = {}
        self.path_conditions: List[z3.BoolRef] = []
        self.current_function: str = "<module>"

    def analyze_source(self, source_code: str) -> List[VerificationBug]:
        tree = ast.parse(source_code)
        self.visit(tree)
        return self.bugs

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.current_function = node.name
        self.symbolic_solver = SymbolicSolver()
        self.env = {}
        self.path_conditions = []

        for arg in node.args.args:
            self.env[arg.arg] = self.symbolic_solver.declare_int(arg.arg)

        for stmt in node.body:
            self.visit(stmt)

    def visit_Assign(self, node: ast.Assign) -> None:
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
            expr = self._eval_expr(node.value)
            if expr is not None:
                self.env[var_name] = expr

    def visit_If(self, node: ast.If) -> None:
        cond = self._eval_cond(node.test)
        if cond is not None:
            # True branch
            self.path_conditions.append(cond)
            dead_branch = self.symbolic_solver.check_branch_feasibility(
                function_name=self.current_function,
                line_number=node.lineno,
                path_conditions=self.path_conditions,
            )
            if dead_branch:
                self.bugs.append(dead_branch)
            else:
                for stmt in node.body:
                    self.visit(stmt)
            self.path_conditions.pop()

            # False branch
            if node.orelse:
                self.path_conditions.append(z3.Not(cond))
                dead_else = self.symbolic_solver.check_branch_feasibility(
                    function_name=self.current_function,
                    line_number=node.orelse[0].lineno,
                    path_conditions=self.path_conditions,
                )
                if dead_else:
                    self.bugs.append(dead_else)
                else:
                    for stmt in node.orelse:
                        self.visit(stmt)
                self.path_conditions.pop()

    def visit_Return(self, node: ast.Return) -> None:
        if node.value:
            self._eval_expr(node.value)

    def _eval_expr(self, node: ast.AST) -> Optional[z3.ArithRef]:
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return z3.IntVal(node.value)

        if isinstance(node, ast.Name):
            return self.env.get(node.id)

        if isinstance(node, ast.BinOp):
            left = self._eval_expr(node.left)
            right = self._eval_expr(node.right)
            if left is None or right is None:
                return None

            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                bug = self.symbolic_solver.check_zero_division(
                    function_name=self.current_function,
                    line_number=node.lineno,
                    path_conditions=self.path_conditions,
                    divisor_expr=right,
                )
                if bug:
                    self.bugs.append(bug)
                return left / right

        return None

    def _eval_cond(self, node: ast.AST) -> Optional[z3.BoolRef]:
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left = self._eval_expr(node.left)
            right = self._eval_expr(node.comparators[0])
            if left is None or right is None:
                return None

            op = node.ops[0]
            if isinstance(op, ast.Eq):
                return left == right
            if isinstance(op, ast.NotEq):
                return left != right
            if isinstance(op, ast.Lt):
                return left < right
            if isinstance(op, ast.LtE):
                return left <= right
            if isinstance(op, ast.Gt):
                return left > right
            if isinstance(op, ast.GtE):
                return left >= right

        return None
