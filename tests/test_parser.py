# tests du module parser

import os
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parser import analyze_file, count_lines


class TestParser(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, content):
        # helper pour créer un fichier temporaire
        path = os.path.join(self.root, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def test_compte_lignes(self):
        # vérifie le comptage code/commentaires/vides
        source = "import os\n\n# un commentaire\ndef f():\n    return 1\n"
        total, code, comments, blanks = count_lines(source)
        self.assertEqual(total, 5)
        self.assertEqual(blanks, 1)
        self.assertEqual(comments, 1)
        self.assertEqual(code, 3)

    def test_detecte_fonctions_et_classes(self):
        # vérifie l'extraction des fonctions et classes
        path = self._write("a.py", "def foo():\n    pass\n\nclass Bar:\n    def m(self):\n        pass\n")
        analysis = analyze_file(path, "a.py")
        self.assertEqual(len(analysis.functions), 2)
        self.assertEqual(len(analysis.classes), 1)
        self.assertEqual(analysis.classes[0].name, "Bar")

    def test_detecte_imports(self):
        # vérifie l'extraction des importations
        path = self._write("b.py", "import os\nimport sys\nfrom pathlib import Path\nfrom json import loads, dumps\n")
        analysis = analyze_file(path, "b.py")
        self.assertEqual(len(analysis.imports), 4)

    def test_fichier_vide(self):
        # un fichier vide doit être signalé
        path = self._write("empty.py", "")
        analysis = analyze_file(path, "empty.py")
        self.assertTrue(analysis.is_empty)

    def test_erreur_syntaxe(self):
        # un fichier mal formé doit produire une erreur sans planter
        path = self._write("bad.py", "def broken(:\n    pass\n")
        analysis = analyze_file(path, "bad.py")
        self.assertIsNotNone(analysis.parse_error)

    def test_fichier_inexistant(self):
        # un fichier inexistant ne doit pas planter
        analysis = analyze_file("/chemin/inexistant.py", "inexistant.py")
        self.assertIsNotNone(analysis.parse_error)


if __name__ == "__main__":
    unittest.main()