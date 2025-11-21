"""Data export functionality for company data."""

import csv
import json
from pathlib import Path
from typing import List, Dict


def export_to_csv(data: List[Dict[str, str]], output_path: str) -> None:
    """
    Export company data to CSV file.

    Args:
        data: List of company dictionaries
        output_path: Path to output CSV file
    """
    if not data:
        print("Nenhum dado para exportar.")
        return

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    print(f"✓ Dados salvos em CSV: {output_file}")


def export_to_json(data: List[Dict[str, str]], output_path: str) -> None:
    """
    Export company data to JSON file.

    Args:
        data: List of company dictionaries
        output_path: Path to output JSON file
    """
    if not data:
        print("Nenhum dado para exportar.")
        return

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✓ Dados salvos em JSON: {output_file}")
