"""Parcours du projet : je veux savoir ce qu'il y a, où, et de quelle taille

Je me sers de os.walk parce que c'est simple et que je n'ai pas besoin de
plus subtil Les dossiers exclus (venv, .git, etc.) sont filtrés sur place
 sinon os.walk continue de descendre dedans
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .config import AnalyzerConfig, CONFIG_FILES


@dataclass
class FileInfo:
    """Ce que je retiens d'un fichier après le scan"""
    path: str
    relative_path: str
    size: int
    extension: str
    is_python: bool
    is_config: bool


@dataclass
class ScanResult:
    """Tout le résultat du scan, regroupé pour passer aux modules suivants"""
    root: str
    directories: list[str] = field(default_factory=list)
    python_files: list[FileInfo] = field(default_factory=list)
    config_files: list[FileInfo] = field(default_factory=list)
    other_files: list[FileInfo] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def all_files(self):
        return self.python_files + self.config_files + self.other_files

    @property
    def total_files(self):
        return len(self.all_files)

    @property
    def total_size(self):
        return sum(f.size for f in self.all_files)

    def large_files(self, threshold_bytes=100_000):
        """Retourne les fichiers qui dépassent un seuil ( par défaut 100 Ko)"""
        return [f for f in self.all_files if f.size >= threshold_bytes]


def scan_project(config):
    """Parcourt le projet et renvoie un ScanResult

    Lève FileNotFoundError si le chemin n'existe pas
    NotADirectoryError si c'est un fichier
    Les autres erreurs (fichier illisible) sont
    stockées dans result.errors pour ne pas bloquer tout le scan
    """
    root = Path(config.root_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"{root} n'existe pas")
    if not root.is_dir():
        raise NotADirectoryError(f"{root} n'est pas un dossier")

    result = ScanResult(root=str(root))

    for current_root, dirnames, filenames in os.walk(root):
        # Filtre les dossiers exclus 
        # On modifie la liste en place c'est
        # le seul moyen avec os.walk d'empêcher la descente
        dirnames[:] = sorted(d for d in dirnames if d not in config.excluded_dirs)

        current = Path(current_root)
        rel = current.relative_to(root)
        if str(rel) != ".":
            result.directories.append(str(rel))

        for name in sorted(filenames):
            full = current / name
            try:
                size = full.stat().st_size
            except OSError as e:
                # Un fichier qu'on ne peut pas stat on le note et on continue
                result.errors.append(f"skip {full}: {e}")
                continue

            rel_path = str(full.relative_to(root))
            info = FileInfo(
                path=str(full),
                relative_path=rel_path,
                size=size,
                extension=full.suffix,
                is_python=full.suffix == ".py",
                is_config=name in CONFIG_FILES,
            )

            if info.is_python:
                result.python_files.append(info)
            elif info.is_config:
                result.config_files.append(info)
            else:
                result.other_files.append(info)

    return result