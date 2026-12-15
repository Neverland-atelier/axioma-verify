import ast
from typing import Dict, List, Optional
import z3
from axioma.solver import SymbolicSolver, VerificationBug

class SymbolicAnalyzer(ast.NodeVisitor):
    """Walks Python ASTs, isolates proof obligations, and builds symbolic execution paths."""

    def __init__(self) -> None:
        self.bugs: List[VerificationBug] = []
        self.symbolic_solver = SymbolicSolver()
        self.env: Dict[str, z3.ArithRef] = {}
        self.path_conditions: List[z3.BoolRef] = []
        self.safety_assumptions: List[z3.BoolRef] = []
        self.current_function: str = "<module>"
        self.postconditions: List[str] = []

    def analyze_source(self, source_code: str) -> List[VerificationBug]:
        tree = ast.parse(source_code)
        self.visit(tree)
        return self.bugs

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.current_function = node.name
        self.symbolic_solver = SymbolicSolver()
        self.env = {}
        self.path_conditions = []
        self.safety_assumptions = []
        self.postconditions = []

        for decorator in node.decorator_list:
            if (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Name)
                and decorator.func.id == "ensures"
                and decorator.args
                and isinstance(decorator.args[0], ast.Constant)
                and isinstance(decorator.args[0].value, str)
            ):
                self.postconditions.append(decorator.args[0].value)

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
            self.path_conditions.append(cond)
            dead_branch = self.symbolic_solver.check_branch_feasibility(
                function_name=self.current_function,
                line_number=node.lineno,
                path_conditions=self.path_conditions,
            )
            true_returns = any(isinstance(s, ast.Return) for s in node.body)
            if dead_branch:
                self.bugs.append(dead_branch)
            else:
                for stmt in node.body:
                    self.visit(stmt)
            self.path_conditions.pop()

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
            elif true_returns:
                self.path_conditions.append(z3.Not(cond))

    def visit_Return(self, node: ast.Return) -> None:
        if node.value:
            ret_expr = self._eval_expr(node.value)
            ret_code = ast.unparse(node.value)
            if ret_expr is not None and self.postconditions:
                prev_result = self.env.get("result")
                self.env["result"] = ret_expr
                for contract_str in self.postconditions:
                    contract_ast = ast.parse(contract_str, mode="eval").body
                    z3_contract = self._eval_cond(contract_ast)
                    if z3_contract is not None:
                        bug = self.symbolic_solver.check_postcondition(
                            function_name=self.current_function,
                            line_number=node.lineno,
                            path_conditions=self.path_conditions,
                            safety_assumptions=self.safety_assumptions,
                            postcondition=z3_contract,
                            contract_str=contract_str,
                            return_code=ret_code,
                            env=self.env,
                        )
                        if bug:
                            self.bugs.append(bug)
                if prev_result is not None:
                    self.env["result"] = prev_result
                else:
                    del self.env["result"]

    def _eval_expr(self, node: ast.AST) -> Optional[z3.ArithRef]:
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return z3.IntVal(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            operand = self._eval_expr(node.operand)
            return -operand if operand is not None else None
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
                divisor_code = ast.unparse(node.right)
                bug = self.symbolic_solver.check_zero_division(
                    function_name=self.current_function,
                    line_number=node.lineno,
                    path_conditions=self.path_conditions,
                    divisor_expr=right,
                    divisor_code=divisor_code,
                    env=self.env,
                )
                if bug:
                    self.bugs.append(bug)
                # Isolate subsequent proof obligations by assuming divisor != 0
                self.safety_assumptions.append(right != 0)
                return left / right
        return None

    def _eval_cond(self, node: ast.AST) -> Optional[z3.BoolRef]:
        if isinstance(node, ast.BoolOp):
            values = [self._eval_cond(v) for v in node.values]
            if any(v is None for v in values):
                return None
            if isinstance(node.op, ast.And):
                return z3.And(*values)
            if isinstance(node.op, ast.Or):
                return z3.Or(*values)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left = self._eval_expr(node.left)
            right = self._eval_expr(node.comparators[0])
            if left is None or right is None:
                left = self._eval_cond(node.left)
                right = self._eval_cond(node.comparators[0])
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
