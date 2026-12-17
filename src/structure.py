# analyse de l'organisation générale du projet

import os
from dataclasses import dataclass, field
from typing import Dict, List

from config import LARGE_CODE_THRESHOLD, is_main_file


@dataclass
class StructureReport:
    # rapport sur la structure du projet
    main_files: List[str] = field(default_factory=list)
    large_code_files: List[str] = field(default_factory=list)
    empty_files: List[str] = field(default_factory=list)
    unreadable_files: List[str] = field(default_factory=list)
    dir_file_counts: Dict[str, int] = field(default_factory=dict)
    empty_dirs: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    tree_lines: List[str] = field(default_factory=list)


def build_tree_lines(root, excluded):
    # construit une représentation textuelle de l'arborescence
    lines = []
    root_name = os.path.basename(os.path.abspath(root))
    lines.append(root_name + "/")

    def walk(current, prefix):
        try:
            entries = sorted(os.listdir(current))
        except OSError:
            return
        entries = [e for e in entries if e not in excluded]
        dirs = [e for e in entries if os.path.isdir(os.path.join(current, e))]
        files = [e for e in entries if os.path.isfile(os.path.join(current, e))]

        items = dirs + files
        for i, item in enumerate(items):
            is_last = i == len(items) - 1
            connector = "└── " if is_last else "├── "
            full = os.path.join(current, item)
            if os.path.isdir(full):
                lines.append(prefix + connector + item + "/")
                new_prefix = prefix + ("    " if is_last else "│   ")
                walk(full, new_prefix)
            else:
                lines.append(prefix + connector + item)

    walk(root, "")
    return lines


def analyze_structure(scan_result, analyses):
    # produit un StructureReport à partir du scan et des analyses
    report = StructureReport()

    # fichiers principaux
    for info in scan_result.python_files:
        base = os.path.basename(info.relative_path)
        if is_main_file(base):
            report.main_files.append(info.relative_path)

    # fichiers avec beaucoup de code, vides ou illisibles
    for analysis in analyses:
        if analysis.is_empty:
            report.empty_files.append(analysis.relative_path)
        if analysis.parse_error:
            report.unreadable_files.append(analysis.relative_path)
        if analysis.code_lines > LARGE_CODE_THRESHOLD:
            report.large_code_files.append(analysis.relative_path)

    # compte les fichiers Python par répertoire
    for info in scan_result.python_files:
        d = os.path.dirname(info.relative_path) or "."
        report.dir_file_counts[d] = report.dir_file_counts.get(d, 0) + 1

    # repère les répertoires sans fichier Python direct
    for d in scan_result.directories:
        count = report.dir_file_counts.get(d, 0)
        if count == 0:
            report.empty_dirs.append(d)

    # avertissements
    if not report.main_files:
        report.warnings.append("aucun fichier principal détecté (main.py, __init__.py, etc)")
    if report.empty_files:
        report.warnings.append(f"{len(report.empty_files)} fichier(s) Python vide(s)")
    if report.unreadable_files:
        report.warnings.append(f"{len(report.unreadable_files)} fichier(s) illisible(s) ou mal formé(s)")
    if report.empty_dirs:
        report.warnings.append(f"{len(report.empty_dirs)} répertoire(s) sans fichier Python direct")
    if not any("tests" in d for d in report.dir_file_counts):
        report.warnings.append("aucun répertoire de tests détecté")

    # arborescence textuelle
    excluded = set(scan_result.directories) - set(scan_result.directories)
    report.tree_lines = build_tree_lines(scan_result.root, set())

    return report