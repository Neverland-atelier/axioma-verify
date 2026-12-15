import json
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from axioma.analyzer import SymbolicAnalyzer

console = Console()

def verify_file(file_path: str, output_json: bool = False) -> None:
    path = Path(file_path)
    if not path.exists():
        if output_json:
            print(json.dumps({"error": f"File '{file_path}' not found"}))
        else:
            console.print(f"[bold red]Error:[/bold red] File '{file_path}' not found.")
        sys.exit(1)

    source = path.read_text(encoding="utf-8")
    analyzer = SymbolicAnalyzer()
    bugs = analyzer.analyze_source(source)

    if output_json:
        certificate = {
            "target": file_path,
            "engine": "Z3 Theorem Prover",
            "status": "FAILED" if bugs else "VERIFIED_SAFE",
            "proven_vulnerabilities": [b.to_dict() for b in bugs],
        }
        print(json.dumps(certificate, indent=2))
        sys.exit(1 if bugs else 0)

    console.print(
        Panel.fit(
            f"[bold cyan]AXIOMA[/bold cyan] — Neuro-Symbolic Formal Verifier\n"
            f"Target: [yellow]{file_path}[/yellow] | Engine: [green]Z3 Theorem Prover[/green]",
            border_style="cyan",
        )
    )

    if not bugs:
        console.print("[bold green]✔ Formal Verification Passed:[/bold green] All contracts & paths mathematically proven.")
        return

    table = Table(title="Proven Logic & Contract Vulnerabilities", border_style="red")
    table.add_column("Function", style="cyan", no_wrap=True)
    table.add_column("Line", style="magenta")
    table.add_column("Vulnerability", style="bold red")
    table.add_column("Mathematical Counterexample", style="yellow")

    for bug in bugs:
        ce_str = ", ".join(f"{k} = {v}" for k, v in bug.counterexample.items())
        table.add_row(bug.function_name, str(bug.line_number), bug.bug_type, ce_str)

    console.print(table)
    sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        console.print("[bold yellow]Usage:[/bold yellow] python -m axioma.cli <path_to_python_file> [--json]")
        sys.exit(1)
    is_json = "--json" in sys.argv
    verify_file(sys.argv[1], output_json=is_json)
