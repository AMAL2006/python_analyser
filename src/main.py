"""point d'entrée CLI est python -m src.main <chemin> [options]
 il assemble les briques des autres modules et imprime ou écrit le rapport c'est volontaire
toute la logique vit dans scanner/parser/dependencies/structure/reporter"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import AnalyzerConfig, LARGE_FILE, NEARLY_EMPTY
from .dependencies import analyze_dependencies
from .parser import analyze_python_files
from .reporter import ReportData, render_report, write_report
from .scanner import scan_project
from .structure import analyze_structure


def build_parser():
    """construit le parseur d'arguments"""
    p = argparse.ArgumentParser(
        prog="python_analyzer",
        description="Analyse un projet Python et génère un rapport",
    )
    p.add_argument("path", help="chemin du projet à analyser")
    p.add_argument(
        "-f", "--format",
        choices=["txt", "json", "html"],
        default="txt",
        help="format du rapport (défaut : txt)",
    )
    p.add_argument(
        "-o", "--output",
        default=None,
        help="fichier de sortie (défaut : affichage terminal)",
    )
    p.add_argument(
        "--exclude",
        nargs="*",
        default=[],
        help="dossiers supplémentaires à ignorer",
    )
    p.add_argument(
        "--large-threshold",
        type=int,
        default=LARGE_FILE,
        help=f"seuil en lignes pour un fichier volumineux (défaut : {LARGE_FILE})",
    )
    p.add_argument(
        "--empty-threshold",
        type=int,
        default=NEARLY_EMPTY,
        help=f"seuil en lignes pour un fichier quasi-vide (défaut : {NEARLY_EMPTY})",
    )
    p.add_argument(
        "--project-name",
        default=None,
        help="nom du projet (défaut : nom du dossier)",
    )
    return p


def analyze(path, fmt="txt", output=None, excludes=None,
            large_threshold=LARGE_FILE, empty_threshold=NEARLY_EMPTY,
            project_name=None):
    """pipeline scan -> parse -> deps -> structure -> ReportData
     séparé de main() pour pouvoir être appelé depuis les tests sans passer par la ligne de commande"""
    root = Path(path).resolve()

    config = AnalyzerConfig(
        root_path=str(root),
        large_file_threshold=large_threshold,
        empty_file_threshold=empty_threshold,
        report_format=fmt,
    )
    if excludes:
        config.excluded_dirs.update(excludes)

    # scanner 
    scan = scan_project(config)

    #analyser chaque fichier .py
    analyses = analyze_python_files(scan, config)

    # regarder les dépendances
    config_paths = [c.path for c in scan.config_files]
    deps = analyze_dependencies(
        analyses, config_paths,
        project_name=project_name or root.name,
    )

    #regarder la structure
    structure = analyze_structure(scan, analyses, config)

    #on emballe tout
    data = ReportData(
        project_name=project_name or root.name,
        project_root=str(root),
        scan=scan,
        analyses=analyses,
        dependencies=deps,
        structure=structure,
    )

    if output:
        write_report(data, fmt, output)

    return data


def main(argv=None):
    """renvoie un code de sortie (0 = ok)"""
    args = build_parser().parse_args(argv)

    try:
        data = analyze(
            path=args.path,
            fmt=args.format,
            output=args.output,
            excludes=args.exclude,
            large_threshold=args.large_threshold,
            empty_threshold=args.empty_threshold,
            project_name=args.project_name,
        )
    except FileNotFoundError as e:
        print(f"[erreur] {e}", file=sys.stderr)
        return 1
    except NotADirectoryError as e:
        print(f"[erreur] {e}", file=sys.stderr)
        return 1
    except Exception as e:  #gerer leserreurs inattendues
        print(f"[erreur inattendue] {e}", file=sys.stderr)
        return 2

    if args.output:
        print(f"Rapport écrit dans {args.output}")
    else:
        print(render_report(data, args.format))

    return 0


if __name__ == "__main__":
    sys.exit(main())