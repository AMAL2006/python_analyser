"""Analyse de la structure générale du projet

Ce module ne lit pas les fichiers .py (c'est le rôle de parser.py)
Il regarde plutôt la forme du projet : quels fichiers sont
"principaux" lesquels sont anormalement gros ou vides, quels
répertoires ne contiennent aucun .py et il produit l'arborescence
textuelle qu'on mettra dans le rapport
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .config import AnalyzerConfig, MAIN_FILES
from .parser import FileAnalysis
from .scanner import ScanResult


@dataclass
class StructureReport:
    main_files: list[str] = field(default_factory=list)
    large_files: list[str] = field(default_factory=list)
    empty_files: list[str] = field(default_factory=list)
    unused_dirs: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    tree: str = ""


def _build_tree(scan, root):
    """Construit une représentation textuelle de l'arborescence

    J'affiche le nom de la racine les répertoires et les
    fichiers l'indentation est calculée à partir du nombre de '/'
    dans le chemin relatif : simple et suffisant pour un rapport
    """
    lines = [root.name + "/"]

    for directory in sorted(scan.directories):
        depth = directory.count("/") + 1
        lines.append("  " * depth + Path(directory).name + "/")

    for f in sorted(scan.all_files, key=lambda x: x.relative_path):
        depth = f.relative_path.count("/")
        lines.append("  " * (depth + 1) + Path(f.relative_path).name)

    return "\n".join(lines)


def analyze_structure(scan, analyses, config):
    """analyse la forme du projet et renvoie un StructureReport"""
    report = StructureReport()
    root = Path(scan.root)
    report.tree = _build_tree(scan, root)

    #Fichiers principaux (main.py, __init__.py, etc.)
    for info in scan.python_files:
        name = Path(info.relative_path).name
        if name in MAIN_FILES:
            report.main_files.append(info.relative_path)

    #Fichiers volumineux et quasi-vides
    for analysis in analyses:
        if analysis.total_lines >= config.large_file_threshold:
            report.large_files.append(analysis.relative_path)
        if analysis.total_lines <= config.empty_file_threshold:
            report.empty_files.append(analysis.relative_path)

    #répertoires qui ne contiennent aucun .py (directement ou non)
    #on construit l'ensemble des chemins de dossiers qui contiennent
    #au moins un .py quelque part en dessous
    dirs_with_py = set()
    for info in scan.python_files:
        parts = Path(info.relative_path).parts[:-1]
        for i in range(1, len(parts) + 1):
            dirs_with_py.add("/".join(parts[:i]))

    for directory in scan.directories:
        if directory not in dirs_with_py:
            report.unused_dirs.append(directory)

    #avertissements basiques
    #pas de __init__.py le projet n'est probablement pas un package.
    if not any(Path(a.relative_path).name == "__init__.py" for a in analyses):
        report.warnings.append(
            "Aucun __init__.py détecté, le projet n'est peut-être pas un package"
        )

    #pas de fichier de config c'est bizare pour un vrai projet
    if not scan.config_files:
        report.warnings.append(
            "aucun fichier de configuration (requirements.txt pyproject.toml...)"
        )

    #remonte les erreurs du parser dans les warnings
    for analysis in analyses:
        if analysis.parse_error:
            report.warnings.append(
                f"Syntaxe invalide dans {analysis.relative_path} : "
                f"{analysis.parse_error}"
            )
        if analysis.read_error:
            report.warnings.append(
                f"Fichier illisible {analysis.relative_path} : "
                f"{analysis.read_error}"
            )

    return report