# configuration globale de l'application

import os
SUPPORTED_FORMATS = ("txt", "html", "json")

# repertoires exclus par defaut lors du parcours
DEFAULT_EXCLUDED_DIRS = {
    ".git",
    "venv",
    ".venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    "build",
    "dist",
    ".idea",
    ".vscode",
}

# extensions de fichiers de configuration reconnues
CONFIG_FILES = {
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "pyproject.toml",
    "Pipfile",
    "tox.ini",
    ".flake8",
    ".pylintrc",
}

# seuil en octets au-delà duquel un fichier est considéré comme volumineux
LARGE_FILE_THRESHOLD = 100 * 1024  # 100 Ko

# seuil en nombre de lignes au-delà duquel un fichier est considéré comme gros
LARGE_CODE_THRESHOLD = 300

# seuil en nombre de lignes pour signaler une fonction trop longue
LONG_FUNCTION_THRESHOLD = 50

# noms de fichiers principaux reconnus
MAIN_FILES = {
    "main.py",
    "__init__.py",
    "__main__.py",
    "app.py",
    "run.py",
    "manage.py",
}

# formats de rapport supportés
SUPPORTED_FORMATS = ("txt", "html", "json")


def get_excluded_dirs(extra=None):
    # retourne l'ensemble des répertoires à exclure
    excluded = set(DEFAULT_EXCLUDED_DIRS)
    if extra:
        excluded.update(extra)
    return excluded


def is_config_file(filename):
    # vérifie si un fichier fait partie des fichiers de configuration connus
    return filename in CONFIG_FILES


def is_main_file(filename):
    # vérifie si un fichier est un point d'entrée probable
    return filename in MAIN_FILES


def is_large_file(size_bytes):
    # indique si un fichier dépasse le seuil de taille
    return size_bytes > LARGE_FILE_THRESHOLD
