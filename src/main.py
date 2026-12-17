 #!/usr/bin/env python3
# point d'entrée de l'analyseur de projets Python

import argparse
import os
import sys

from config import SUPPORTED_FORMATS
from scanner import scan_project
from parser import analyze_files, find_largest_functions, find_largest_classes
from dependencies import analyze_dependencies
from structure import analyze_structure
from reporter import generate_report


def parse_args(argv=None):
    # définit et lit les arguments de la ligne de commande
    parser = argparse.ArgumentParser(
        description="Analyse un projet Python et génère un rapport"
    )
    parser.add_argument(
        "path",
        help="chemin du répertoire du projet à analyser",
    )
    parser.add_argument(
        "--format",
        choices=SUPPORTED_FORMATS,
        default="txt",
        help="format du rapport (défaut : txt)",
    )
    parser.add_argument(
        "--output",
        help="chemin du fichier de sortie (défaut : rapport.<format>)",
    )
    parser.add_argument(
        "--exclude",
        default="",
        help="répertoires supplémentaires à exclure, séparés par des virgules",
    )
    return parser.parse_args(argv)


def run_analysis(path, fmt, output, extra_excluded):
    # orchestre les différentes étapes de l'analyse
    if not os.path.isdir(path):
        print(f"erreur : '{path}' n'est pas un répertoire valide", file=sys.stderr)
        return 1

    print(f"Analyse du projet : {path}")

    print("  [1/5] parcours des fichiers ...")
    scan_result = scan_project(path, extra_excluded)

    print("  [2/5] analyse des fichiers Python ...")
    analyses = analyze_files(scan_result.python_files)

    print("  [3/5] analyse des dépendances ...")
    dependencies = analyze_dependencies(scan_result, analyses)

    print("  [4/5] analyse de la structure ...")
    structure = analyze_structure(scan_result, analyses)

    print("  [5/5] génération du rapport ...")
    largest_funcs = find_largest_functions(analyses)
    largest_classes = find_largest_classes(analyses)

    output_path = output or f"rapport.{fmt}"
    final_path = generate_report(
        fmt, scan_result, analyses, dependencies, structure,
        largest_funcs, largest_classes, output_path,
    )

    print(f"Rapport généré : {final_path}")
    return 0


def main(argv=None):
    # fonction principale
    args = parse_args(argv)
    extra = set()
    if args.exclude:
        extra = {d.strip() for d in args.exclude.split(",") if d.strip()}

    try:
        return run_analysis(args.path, args.format, args.output, extra)
    except Exception as e:
        print(f"erreur inattendue : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())