"""
CLI : python -m nanotracker --tracking_dir ./tracking --out report.html
"""

import argparse
import sys
from pathlib import Path

from .plot import generate_report


def main():
    parser = argparse.ArgumentParser(
        prog="nanotracker",
        description="Génère un rapport HTML à partir d'un dossier de tracking nanotracker.",
    )
    parser.add_argument("--tracking_dir", default="./tracking",
                        help="Dossier de tracking (défaut : ./tracking)")
    parser.add_argument("--out", default="./report.html",
                        help="Fichier HTML de sortie (défaut : ./report.html)")
    parser.add_argument("--title", default="Training runs",
                        help="Titre de la page HTML")
    args = parser.parse_args()

    tracking_dir = str(Path(args.tracking_dir).resolve())
    out_path     = str(Path(args.out).resolve())

    print(f"Lecture des runs depuis : {tracking_dir}")
    generate_report(tracking_dir, out_path, title=args.title)
    print(f"Rapport : {out_path}")


if __name__ == "__main__":
    main()
