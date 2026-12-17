# parcours récursif d'un projet et collecte des informations sur les fichiers

import os
from dataclasses import dataclass, field
from typing import List, Set

from config import get_excluded_dirs, is_config_file, is_large_file


@dataclass
class FileInfo:
    # informations de base sur un fichier rencontré
    path: str
    relative_path: str
    size: int
    is_python: bool
    is_config: bool
    is_large: bool


@dataclass
class ScanResult:
    # résultat complet du parcours d'un projet
    root: str
    python_files: List[FileInfo] = field(default_factory=list)
    config_files: List[FileInfo] = field(default_factory=list)
    other_files: List[FileInfo] = field(default_factory=list)
    directories: List[str] = field(default_factory=list)
    large_files: List[FileInfo] = field(default_factory=list)
    total_files: int = 0
    total_size: int = 0
    errors: List[str] = field(default_factory=list)


def scan_project(root_path, extra_excluded=None):
    # parcourt un projet et retourne un ScanResult
    if not os.path.isdir(root_path):
        raise ValueError(f"le répertoire n'existe pas : {root_path}")

    excluded = get_excluded_dirs(extra_excluded)
    result = ScanResult(root=os.path.abspath(root_path))

    for current_dir, dirnames, filenames in os.walk(root_path):
        # filtre les répertoires exclus en modifiant dirnames en place
        dirnames[:] = [d for d in dirnames if d not in excluded]

        rel_dir = os.path.relpath(current_dir, root_path)
        if rel_dir != ".":
            result.directories.append(rel_dir)

        for filename in filenames:
            full_path = os.path.join(current_dir, filename)
            try:
                size = os.path.getsize(full_path)
            except OSError as e:
                result.errors.append(f"impossible de lire {full_path} : {e}")
                continue

            rel_path = os.path.relpath(full_path, root_path)
            info = FileInfo(
                path=full_path,
                relative_path=rel_path,
                size=size,
                is_python=filename.endswith(".py"),
                is_config=is_config_file(filename),
                is_large=is_large_file(size),
            )

            result.total_files += 1
            result.total_size += size

            if info.is_python:
                result.python_files.append(info)
            elif info.is_config:
                result.config_files.append(info)
            else:
                result.other_files.append(info)

            if info.is_large:
                result.large_files.append(info)

    return result


def format_size(size_bytes):
    # convertit une taille en octets en chaîne lisible
    for unit in ("o", "Ko", "Mo", "Go"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} To"