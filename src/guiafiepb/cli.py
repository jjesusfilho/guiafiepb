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

  # Buscar TODAS as empresas automaticamente
  guiafiepb --all

  # Buscar todas a partir de um ID específico
  guiafiepb --all --start-id 100

  # Ajustar quantos IDs não encontrados antes de parar
  guiafiepb --all --max-missing 50

  # Salvar IDs não encontrados em arquivo
  guiafiepb --ids 1-100 --show-missing

  # Buscar todas e salvar IDs não encontrados
  guiafiepb --all --show-missing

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
        "--all",
        action="store_true",
        help="Buscar todos os IDs automaticamente até não encontrar mais empresas",
    )

    parser.add_argument(
        "--start-id",
        type=int,
        default=1,
        help="ID inicial quando usar --all (default: 1)",
    )

    parser.add_argument(
        "--max-missing",
        type=int,
        default=20,
        help="Número de IDs consecutivos não encontrados para parar quando usar --all (default: 20)",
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

    parser.add_argument(
        "--show-missing",
        action="store_true",
        help="Salvar arquivo com IDs não encontrados",
    )

    args = parser.parse_args()

    # Validate that at least one source is provided
    if not args.ids and not args.file and not args.all:
        parser.print_help()
        print("\n❌ Erro: Você deve especificar --ids, --file, ou --all\n")
        sys.exit(1)

    # Initialize scraper
    scraper = FIEPBScraper(delay=args.delay)

    # Fetch companies based on mode
    missing_ids = []

    if args.all:
        # Fetch all companies automatically
        companies, missing_ids = scraper.fetch_all(
            start_id=args.start_id,
            max_consecutive_missing=args.max_missing,
            track_missing=args.show_missing
        )
    else:
        # Parse IDs from --ids or --file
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
        companies, missing_ids = scraper.fetch_multiple(company_ids, track_missing=args.show_missing)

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

    # Export missing IDs if requested
    if args.show_missing and missing_ids:
        missing_file = f"{args.output}_missing.txt"
        with open(missing_file, "w", encoding="utf-8") as f:
            for missing_id in missing_ids:
                f.write(f"{missing_id}\n")
        print(f"✗ IDs não encontrados salvos em: {missing_file}")
        print(f"   Total: {len(missing_ids)} IDs")

    print("\n✅ Concluído!")


if __name__ == "__main__":
    main()
