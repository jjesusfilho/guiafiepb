"""Command-line interface for guiafiepb."""

import argparse
import sys
from pathlib import Path

from guiafiepb.scraper import FIEPBScraper
from guiafiepb.exporter import export_to_csv, export_to_json


def parse_ids(ids_input: str) -> list[int]:
    """
    Parse company IDs from string input.

    Accepts:
    - Comma-separated: "1,2,3,4"
    - Range: "1-10"
    - Mixed: "1,2,5-8,10"

    Args:
        ids_input: String with IDs

    Returns:
        List of integer IDs
    """
    ids = []

    for part in ids_input.split(","):
        part = part.strip()

        if "-" in part:
            # Range: "1-10"
            start, end = part.split("-")
            ids.extend(range(int(start), int(end) + 1))
        else:
            # Single ID
            ids.append(int(part))

    return sorted(set(ids))  # Remove duplicates and sort


def read_ids_from_file(file_path: str) -> list[int]:
    """
    Read company IDs from a file (one per line or comma-separated).

    Args:
        file_path: Path to file with IDs

    Returns:
        List of integer IDs
    """
    path = Path(file_path)

    if not path.exists():
        print(f"Erro: Arquivo não encontrado: {file_path}")
        sys.exit(1)

    content = path.read_text().strip()

    # Try to parse as comma-separated first
    if "," in content:
        return parse_ids(content)

    # Otherwise, parse line by line
    ids = []
    for line in content.split("\n"):
        line = line.strip()
        if line and line.isdigit():
            ids.append(int(line))

    return sorted(set(ids))


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Scraper para o Guia Industrial da FIEPB",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:

  # Buscar empresas com IDs específicos
  guiafiepb --ids 1,2,3,4,5

  # Buscar um intervalo de IDs
  guiafiepb --ids 1-100

  # Buscar IDs de um arquivo
  guiafiepb --file ids.txt

  # Especificar formato de saída
  guiafiepb --ids 1-10 --format json --output empresas.json

  # Ajustar delay entre requisições
  guiafiepb --ids 1-50 --delay 0.5
        """,
    )

    parser.add_argument(
        "--ids",
        type=str,
        help="IDs das empresas (ex: 1,2,3 ou 1-10 ou 1,2,5-8)",
    )

    parser.add_argument(
        "--file",
        type=str,
        help="Arquivo com lista de IDs (um por linha ou separados por vírgula)",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default="empresas_fiepb",
        help="Nome do arquivo de saída (sem extensão, default: empresas_fiepb)",
    )

    parser.add_argument(
        "--format",
        "-f",
        choices=["csv", "json", "both"],
        default="csv",
        help="Formato de saída (default: csv)",
    )

    parser.add_argument(
        "--delay",
        "-d",
        type=float,
        default=1.0,
        help="Delay em segundos entre requisições (default: 1.0)",
    )

    args = parser.parse_args()

    # Validate that either --ids or --file is provided
    if not args.ids and not args.file:
        parser.print_help()
        print("\n❌ Erro: Você deve especificar --ids ou --file\n")
        sys.exit(1)

    # Parse IDs
    if args.file:
        company_ids = read_ids_from_file(args.file)
    else:
        try:
            company_ids = parse_ids(args.ids)
        except ValueError as e:
            print(f"❌ Erro ao processar IDs: {e}")
            sys.exit(1)

    if not company_ids:
        print("❌ Nenhum ID válido fornecido")
        sys.exit(1)

    print(f"🔍 Buscando {len(company_ids)} empresa(s)...")
    print(f"⏱️  Delay entre requisições: {args.delay}s\n")

    # Scrape data
    scraper = FIEPBScraper(delay=args.delay)
    companies = scraper.fetch_multiple(company_ids)

    if not companies:
        print("\n❌ Nenhuma empresa encontrada")
        sys.exit(1)

    print(f"\n✓ Total de empresas encontradas: {len(companies)}\n")

    # Export data
    if args.format in ["csv", "both"]:
        output_csv = f"{args.output}.csv"
        export_to_csv(companies, output_csv)

    if args.format in ["json", "both"]:
        output_json = f"{args.output}.json"
        export_to_json(companies, output_json)

    print("\n✅ Concluído!")


if __name__ == "__main__":
    main()
