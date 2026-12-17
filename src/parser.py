# analyse AST des fichiers Python pour en extraire des métriques

import ast
from dataclasses import dataclass, field
from typing import List, Optional

from config import LONG_FUNCTION_THRESHOLD


@dataclass
class FunctionInfo:
    # informations sur une fonction ou méthode
    name: str
    lineno: int
    end_lineno: int
    line_count: int
    args_count: int
    is_async: bool
    class_name: Optional[str] = None


@dataclass
class ClassInfo:
    # informations sur une classe
    name: str
    lineno: int
    end_lineno: int
    line_count: int
    methods_count: int


@dataclass
class ImportInfo:
    # informations sur une importation
    module: str
    names: List[str] = field(default_factory=list)
    is_from: bool = False
    lineno: int = 0


@dataclass
class FileAnalysis:
    # résultat d'analyse du fichier Python
    path: str
    relative_path: str
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    functions: List[FunctionInfo] = field(default_factory=list)
    classes: List[ClassInfo] = field(default_factory=list)
    imports: List[ImportInfo] = field(default_factory=list)
    parse_error: Optional[str] = None
    is_empty: bool = False
    long_functions: List[FunctionInfo] = field(default_factory=list)


def count_lines(source):
    # compte lignes de code et commentaires et lignes vides
    total = 0
    code = 0
    comments = 0
    blanks = 0

    for line in source.splitlines():
        total += 1
        stripped = line.strip()
        if not stripped:
            blanks += 1
        elif stripped.startswith("#"):
            comments += 1
        else:
            code += 1

    return total, code, comments, blanks


def extract_imports(tree):
    # parcourt l'AST et retourne la liste des importations
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(ImportInfo(
                    module=alias.name,
                    names=[],
                    is_from=False,
                    lineno=node.lineno,
                ))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = [alias.name for alias in node.names]
            imports.append(ImportInfo(
                module=module,
                names=names,
                is_from=True,
                lineno=node.lineno,
            ))
    return imports


def extract_functions_and_classes(tree):
    # extrait les fonctions et classes de l'AST
    functions = []
    classes = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno)
            func = FunctionInfo(
                name=node.name,
                lineno=node.lineno,
                end_lineno=end,
                line_count=end - node.lineno + 1,
                args_count=len(node.args.args),
                is_async=isinstance(node, ast.AsyncFunctionDef),
            )
            functions.append(func)

        elif isinstance(node, ast.ClassDef):
            end = getattr(node, "end_lineno", node.lineno)
            methods = sum(
                1 for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
            cls = ClassInfo(
                name=node.name,
                lineno=node.lineno,
                end_lineno=end,
                line_count=end - node.lineno + 1,
                methods_count=methods,
            )
            classes.append(cls)

    return functions, classes


def analyze_file(path, relative_path):
    # analyse un fichier Python et retourne un fileanalysis
    analysis = FileAnalysis(path=path, relative_path=relative_path)

    try:
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
    except (OSError, UnicodeDecodeError) as e:
        analysis.parse_error = f"lecture impossible : {e}"
        return analysis

    if not source.strip():
        analysis.is_empty = True
        return analysis

    total, code, comments, blanks = count_lines(source)
    analysis.total_lines = total
    analysis.code_lines = code
    analysis.comment_lines = comments
    analysis.blank_lines = blanks

    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as e:
        analysis.parse_error = f"erreur de syntaxe ligne {e.lineno} : {e.msg}"
        return analysis

    analysis.functions, analysis.classes = extract_functions_and_classes(tree)
    analysis.imports = extract_imports(tree)

    # repère les fonctions considérées comme trop longues
    analysis.long_functions = [
        f for f in analysis.functions if f.line_count > LONG_FUNCTION_THRESHOLD
    ]

    return analysis


def analyze_files(file_infos):
    # analyse une liste de FileInfo et retourne la liste des analyses
    results = []
    for info in file_infos:
        results.append(analyze_file(info.path, info.relative_path))
    return results


def find_largest_functions(analyses, limit=10):
    # retourne les fonctions les plus volumineuses tous fichiers confondus
    all_funcs = []
    for analysis in analyses:
        for func in analysis.functions:
            all_funcs.append((analysis.relative_path, func))
    all_funcs.sort(key=lambda x: x[1].line_count, reverse=True)
    return all_funcs[:limit]
