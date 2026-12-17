# tests du module reporter

import json
import os
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scanner import scan_project
from parser import analyze_files, find_largest_functions, find_largest_classes
from dependencies import analyze_dependencies
from structure import analyze_structure
from reporter import generate_report, generate_txt, generate_json, generate_html


class TestReporter(unittest.TestCase):

    def setUp(self):
        # crée un petit projet temporaire pour générer des rapports
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

        with open(os.path.join(self.root, "main.py"), "w") as f:
            f.write("import os\n\ndef hello():\n    print('hi')\n\nclass App:\n    def run(self):\n        pass\n")
        with open(os.path.join(self.root, "requirements.txt"), "w") as f:
            f.write("requests\n")

    def tearDown(self):
        self.tmp.cleanup()

    def _build_context(self):
        # prépare toutes les données nécessaires aux générateurs
        scan = scan_project(self.root)
        analyses = analyze_files(scan.python_files)
        deps = analyze_dependencies(scan, analyses)
        struct = analyze_structure(scan, analyses)
        funcs = find_largest_functions(analyses)
        classes = find_largest_classes(analyses)
        return scan, analyses, deps, struct, funcs, classes

    def test_generate_txt_contient_sections(self):
        # vérifie que le rapport texte contient les sections attendues
        scan, analyses, deps, struct, funcs, classes = self._build_context()
        content = generate_txt(scan, analyses, deps, struct, funcs, classes)
        self.assertIn("RAPPORT D'ANALYSE", content)
        self.assertIn("STATISTIQUES GLOBALES", content)
        self.assertIn("DÉPENDANCES", content)
        self.assertIn("main.py", content)

    def test_generate_json_valide(self):
        # vérifie que le rapport JSON est bien formé et parsable
        scan, analyses, deps, struct, funcs, classes = self._build_context()
        content = generate_json(scan, analyses, deps, struct, funcs, classes)
        data = json.loads(content)
        self.assertIn("statistiques", data)
        self.assertIn("fichiers", data)
        self.assertIn("dependances", data)
        self.assertEqual(len(data["fichiers"]), 1)

    def test_generate_html_contient_balises(self):
        # vérifie que le rapport HTML contient les balises de base
        scan, analyses, deps, struct, funcs, classes = self._build_context()
        content = generate_html(scan, analyses, deps, struct, funcs, classes)
        self.assertIn("<!DOCTYPE html>", content)
        self.assertIn("<table>", content)
        self.assertIn("main.py", content)

    def test_generate_report_ecrit_fichier(self):
        # vérifie que generate_report écrit bien le fichier demandé
        scan, analyses, deps, struct, funcs, classes = self._build_context()
        out = os.path.join(self.root, "rapport.json")
        path = generate_report("json", scan, analyses, deps, struct, funcs, classes, out)
        self.assertTrue(os.path.isfile(path))
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn("projet", data)

    def test_format_invalide(self):
        # un format non supporté doit lever une exception
        scan, analyses, deps, struct, funcs, classes = self._build_context()
        with self.assertRaises(ValueError):
            generate_report("pdf", scan, analyses, deps, struct, funcs, classes, "/tmp/x")


if __name__ == "__main__":
    unittest.main()