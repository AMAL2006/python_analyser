# tests du module scanner

import os
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scanner import scan_project, format_size


class TestScanner(unittest.TestCase):

    def setUp(self):
        # crée un projet temporaire pour les tests
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

        # crée une arborescence simple
        os.makedirs(os.path.join(self.root, "pkg"))
        os.makedirs(os.path.join(self.root, "tests"))
        os.makedirs(os.path.join(self.root, ".git"))
        os.makedirs(os.path.join(self.root, "venv"))

        # fichiers Python
        with open(os.path.join(self.root, "main.py"), "w") as f:
            f.write("print('hello')\n")
        with open(os.path.join(self.root, "pkg", "mod.py"), "w") as f:
            f.write("def foo():\n    return 1\n")
        with open(os.path.join(self.root, "tests", "test_mod.py"), "w") as f:
            f.write("import unittest\n")

        # fichier de config
        with open(os.path.join(self.root, "requirements.txt"), "w") as f:
            f.write("requests\n")

        # fichiers dans répertoires exclus
        with open(os.path.join(self.root, ".git", "config"), "w") as f:
            f.write("git config")
        with open(os.path.join(self.root, "venv", "lib.py"), "w") as f:
            f.write("x = 1\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_trouve_fichiers_python(self):
        # vérifie que les fichiers .py sont détectés
        result = scan_project(self.root)
        paths = [f.relative_path for f in result.python_files]
        self.assertIn("main.py", paths)
        self.assertIn(os.path.join("pkg", "mod.py"), paths)
        self.assertIn(os.path.join("tests", "test_mod.py"), paths)

    def test_scan_exclut_repertoires(self):
        # vérifie que .git et venv sont exclus
        result = scan_project(self.root)
        paths = [f.relative_path for f in result.python_files]
        self.assertNotIn(os.path.join("venv", "lib.py"), paths)
        for p in paths:
            self.assertNotIn(".git", p)

    def test_scan_detecte_config(self):
        # vérifie la détection des fichiers de configuration
        result = scan_project(self.root)
        configs = [f.relative_path for f in result.config_files]
        self.assertIn("requirements.txt", configs)

    def test_scan_compte_fichiers(self):
        # vérifie les compteurs globaux
        result = scan_project(self.root)
        self.assertGreaterEqual(result.total_files, 4)
        self.assertGreater(result.total_size, 0)

    def test_scan_repertoire_inexistant(self):
        # un chemin inexistant doit lever une exception
        with self.assertRaises(ValueError):
            scan_project("/chemin/qui/nexiste/pas")

    def test_format_size(self):
        # vérifie la conversion des tailles
        self.assertEqual(format_size(500), "500.0 o")
        self.assertIn("Ko", format_size(2048))


if __name__ == "__main__":
    unittest.main()