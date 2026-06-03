import json
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from config import load_settings
from fuseki_client import FusekiClient
from llm_client import LLMClient
from pipeline import QueryPipeline

console = Console()


def save_run_output(output: dict) -> Path:
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"run_{timestamp}.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)

    return output_path


def print_header() -> None:
    title = Text("Template-based Knowledge Graph QA", style="bold cyan")
    subtitle = Text("Type 'exit' or 'quit' to close the program.", style="dim")
    console.print()
    console.print(Panel.fit(title, border_style="cyan"))
    console.print(subtitle)
    console.print()


def print_answer(answer: str, output_path: Path) -> None:
    console.print()
    console.print(
        Panel(answer, title="Final Answer", border_style="green", padding=(1, 2))
    )
    console.print(f"[dim]Full run output saved to:[/] [bold]{output_path}[/]")
    console.print()


def print_raw_table(raw_result: dict, max_rows: int = 10) -> None:
    if not raw_result.get("results", {}).get("bindings"):
        console.print("[yellow]No raw SPARQL results to display.[/]")
        return

    bindings = raw_result["results"]["bindings"]
    headers = list(bindings[0].keys())
    table = Table(show_header=True, header_style="bold magenta")

    for header in headers:
        table.add_column(header)

    for i, row in enumerate(bindings):
        if i >= max_rows:
            break
        table.add_row(*(row[h]["value"] if h in row else "" for h in headers))

    if len(bindings) > max_rows:
        console.print(f"[dim]Showing first {max_rows} rows out of {len(bindings)}[/]")

    console.print(table)


def print_error(error: Exception) -> None:
    console.print()
    console.print(
        Panel(str(error), title="Error", border_style="red", padding=(1, 2))
    )
    console.print()


def main() -> None:
    settings = load_settings()

    llm_client = LLMClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
    )

    fuseki_client = FusekiClient(query_endpoint=settings.fuseki_query_endpoint)

    pipeline = QueryPipeline(llm_client=llm_client, fuseki_client=fuseki_client)

    print_header()

    while True:
        user_question = Prompt.ask("[bold blue]Question[/]").strip()

        if user_question.lower() in {"exit", "quit"}:
            console.print("[dim]Goodbye.[/]")
            break

        if not user_question:
            continue

        try:
            with console.status("[bold yellow]Processing question...[/]", spinner="dots"):
                output = pipeline.run(user_question)
                output_path = save_run_output(output)

            print_answer(output["final_answer"], output_path)

            print_raw_table(output["raw_result"], max_rows=10)

        except Exception as exc:
            print_error(exc)


if __name__ == "__main__":
    main()