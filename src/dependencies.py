# extraction et comparaison des dépendances d'un projet

import os
import re
from dataclasses import dataclass, field
from typing import List, Set

# modules de la bibliothèque standard à ignorer pour les dépendances externes
STDLIB_MODULES = {
    "os", "sys", "re", "json", "math", "time", "datetime", "pathlib",
    "typing", "dataclasses", "collections", "itertools", "functools",
    "subprocess", "shutil", "tempfile", "argparse", "logging", "unittest",
    "ast", "io", "csv", "html", "urllib", "http", "socket", "threading",
    "multiprocessing", "asyncio", "copy", "pickle", "hashlib", "random",
    "string", "textwrap", "traceback", "warnings", "weakref", "abc",
    "enum", "contextlib", "fractions", "decimal", "statistics", "glob",
    "fnmatch", "linecache", "inspect", "importlib", "pkgutil", "platform",
    "signal", "select", "queue", "heapq", "bisect", "array", "struct",
    "codecs", "unicodedata", "base64", "binascii", "zlib", "gzip",
    "zipfile", "tarfile", "configparser", "tomllib", "sqlite3", "xml",
    "__future__", "builtins", "types", "operator", "pprint", "difflib",
}


@dataclass
class DependencyReport:
    # rapport sur les dépendances d'un projet
    used_modules: Set[str] = field(default_factory=set)
    external_modules: Set[str] = field(default_factory=set)
    stdlib_modules: Set[str] = field(default_factory=set)
    declared: Set[str] = field(default_factory=set)
    unused_declared: Set[str] = field(default_factory=set)
    undeclared_used: Set[str] = field(default_factory=set)
    local_modules: Set[str] = field(default_factory=set)


def normalize_module_name(raw):
    # normalise un nom de module extrait d'un import
    # ex: "pkg.sub.mod" -> "pkg"
    if not raw:
        return ""
    return raw.split(".")[0]


def parse_requirements(path):
    # lit un fichier requirements.txt et retourne l'ensemble des paquets
    packages = set()
    if not os.path.isfile(path):
        return packages

    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # ignore les options de ligne (-r, -e, etc)
                if line.startswith("-"):
                    continue
                # extrait le nom du paquet avant les éventuels opérateurs
                match = re.match(r"^([A-Za-z0-9_.\-]+)", line)
                if match:
                    name = match.group(1).lower().replace("-", "_")
                    packages.add(name)
    except OSError:
        pass

    return packages


def collect_used_modules(analyses):
    # parcourt les analyses et retourne l'ensemble des modules importés
    used = set()
    for analysis in analyses:
        for imp in analysis.imports:
            name = normalize_module_name(imp.module)
            if name:
                used.add(name)
            # pour les "from x import y", y peut être un sous-module
            if imp.is_from:
                for sub in imp.names:
                    if sub != "*":
                        used.add(normalize_module_name(sub))
    return used


def detect_local_modules(scan_result):
    # identifie les modules locaux du projet à partir des noms de fichiers
    local = set()
    for info in scan_result.python_files:
        base = os.path.basename(info.relative_path)
        name = base[:-3] if base.endswith(".py") else base
        if name and name != "__init__":
            local.add(name)
    for d in scan_result.directories:
        first = d.split(os.sep)[0]
        if first and not first.startswith("."):
            local.add(first)
    return local


def analyze_dependencies(scan_result, analyses):
    # produit un DependencyReport à partir du scan et des analyses
    report = DependencyReport()

    used = collect_used_modules(analyses)
    report.used_modules = used

    local = detect_local_modules(scan_result)
    report.local_modules = local

    # classe chaque module utilisé
    for mod in used:
        if mod in local:
            continue
        if mod in STDLIB_MODULES:
            report.stdlib_modules.add(mod)
        else:
            report.external_modules.add(mod)

    # lit le requirements.txt à la racine du projet
    req_path = os.path.join(scan_result.root, "requirements.txt")
    declared = parse_requirements(req_path)
    report.declared = declared

    # normalise les modules externes utilisés pour comparaison
    used_normalized = {m.lower().replace("-", "_") for m in report.external_modules}

    # dépendances déclarées mais non utilisées
    for pkg in declared:
        if pkg not in used_normalized:
            report.unused_declared.add(pkg)

    # dépendances utilisées mais non déclarées
    for mod in report.external_modules:
        norm = mod.lower().replace("-", "_")
        if declared and norm not in declared:
            report.undeclared_used.add(mod)

    return report