"""Testes da importacao usando apenas pastas temporarias, sem tocar no dataset real."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

import yaml

from preparar_dataset import importar, validar_dataset

ROOT = Path(__file__).resolve().parents[1]


class DatasetTests(unittest.TestCase):
    def setUp(self):
        (ROOT / '.tmp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / '.tmp')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'fonte'
        self.target = self.root / 'destino'
        self.source.mkdir()
        self.config = self.root / 'data.yaml'
        self.config.write_text(yaml.safe_dump({
            'path': str(self.target), 'train': 'train/images',
            'val': 'valid/images', 'test': 'test/images', 'nc': 5,
            'names': ['outro', 'papel', 'plástico', 'vidro', 'orgânico'],
        }, allow_unicode=True), encoding='utf-8')
        (self.source / 'data.yaml').write_text(
            "nc: 1\nnames: ['organic']\n", encoding='utf-8')
        for split in ('train', 'valid', 'test'):
            self.pair(self.source, split, 'foto', '0 0.5 0.6 0.2 0.3\n')
            for category in range(4):
                self.pair(self.target, split, f'existente_{category}',
                          f'{category} 0.5 0.5 0.2 0.2\n')

    def pair(self, root, split, stem, label):
        for folder in ('images', 'labels'):
            (root / split / folder).mkdir(parents=True, exist_ok=True)
        # A rotina confere pares e labels; decodificacao de pixels cabe ao YOLO.
        (root / split / 'images' / f'{stem}.jpg').write_bytes(f'{root.name}-{split}-{stem}'.encode())
        (root / split / 'labels' / f'{stem}.txt').write_text(label, encoding='utf-8')

    def run_import(self, apply=True):
        with redirect_stdout(io.StringIO()):
            importar(self.source, self.config, apply)

    def test_preview_changes_nothing(self):
        self.run_import(False)
        self.assertFalse((self.target / 'train/images/organicos').exists())
        self.assertEqual((self.source / 'train/labels/foto.txt').read_text(), '0 0.5 0.6 0.2 0.3\n')

    def test_remaps_keeps_splits_and_is_repeatable(self):
        self.run_import()
        self.run_import()
        for split in ('train', 'valid', 'test'):
            target = self.target / split
            self.assertEqual((target / 'labels/organicos/foto.txt').read_text(), '4 0.5 0.6 0.2 0.3\n')
            self.assertEqual((target / 'images/organicos/foto.jpg').read_bytes(),
                             (self.source / split / 'images/foto.jpg').read_bytes())
            self.assertEqual(len(list((target / 'images').rglob('*.jpg'))), 5)
        with redirect_stdout(io.StringIO()):
            summary = validar_dataset(self.config)
        self.assertEqual(summary['train']['objetos'][4], 1)

    def test_invalid_last_split_does_not_copy_first_split(self):
        invalid = ['9 0.5 0.5 0.2 0.2', '0 nan 0.5 0.2 0.2',
                   '0 0.5 0.5 -0.1 0.2', '0 0.5 1.2 0.2 0.2',
                   '0 0.1 0.1 0.2 0.2 0.3 0.3']
        for text in invalid:
            with self.subTest(label=text):
                (self.source / 'test/labels/foto.txt').write_text(text)
                with self.assertRaises(ValueError):
                    self.run_import()
                self.assertFalse((self.target / 'train/images/organicos').exists())

    def test_missing_label_is_an_error(self):
        (self.source / 'valid/labels/foto.txt').unlink()
        with self.assertRaisesRegex(ValueError, 'sem label'):
            self.run_import()
        self.assertFalse((self.target / 'train/images/organicos').exists())

    def test_refuses_conflicts_before_any_copy(self):
        target = self.target / 'test/labels/organicos'
        target.mkdir()
        (target / 'foto.txt').write_text('nao alterar')
        with self.assertRaisesRegex(ValueError, 'sobrescrito'):
            self.run_import()
        self.assertFalse((self.target / 'train/images/organicos').exists())
        self.assertEqual((target / 'foto.txt').read_text(), 'nao alterar')

    def test_detects_source_image_leak_between_splits(self):
        (self.source / 'valid/images/foto.jpg').write_bytes(
            (self.source / 'train/images/foto.jpg').read_bytes())
        with self.assertRaisesRegex(ValueError, 'mesma imagem'):
            self.run_import()
        self.assertFalse((self.target / 'train/images/organicos').exists())

    def test_unknown_class_is_not_silently_renamed(self):
        (self.source / 'data.yaml').write_text("nc: 1\nnames: ['banana']\n")
        with self.assertRaisesRegex(ValueError, 'sem correspondência'):
            self.run_import()

    def test_explicit_mapping_imports_apple_and_preserves_source(self):
        source_config = self.source / 'data.yaml'
        source_config.write_text("nc: 1\nnames: ['manzana']\n", encoding='utf-8')
        original_config = source_config.read_bytes()
        with redirect_stdout(io.StringIO()):
            importar(self.source, self.config, False, ['manzana=orgânico'])
        self.assertFalse((self.target / 'train/images/organicos').exists())
        with redirect_stdout(io.StringIO()):
            importar(self.source, self.config, True, ['manzana=orgânico'])
            importar(self.source, self.config, True, ['manzana=orgânico'])
        self.assertEqual(source_config.read_bytes(), original_config)
        self.assertEqual((self.source / 'train/labels/foto.txt').read_text(), '0 0.5 0.6 0.2 0.3\n')
        self.assertEqual((self.target / 'train/labels/organicos/foto.txt').read_text(),
                         '4 0.5 0.6 0.2 0.3\n')

    def test_invalid_explicit_mapping_does_not_copy(self):
        examples = [['banana=orgânico'], ['organic=banana'], ['organic'],
                    ['organic=orgânico', 'organic=papel']]
        for mappings in examples:
            with self.subTest(mappings=mappings), redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, 'Mapeamento'):
                    importar(self.source, self.config, True, mappings)
                self.assertFalse((self.target / 'train/images/organicos').exists())

    def test_missing_organic_prevents_training_validation(self):
        with redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'Classes sem exemplos'):
                validar_dataset(self.config)

    def test_mixed_classes_preserve_their_meaning(self):
        (self.source / 'data.yaml').write_text(
            "nc: 2\nnames: ['papel', 'orgânico']\n", encoding='utf-8')
        for split in ('train', 'valid', 'test'):
            (self.source / split / 'labels/foto.txt').write_text(
                '0 0.5 0.5 0.2 0.2\n1 0.3 0.3 0.1 0.1\n')
        self.run_import()
        self.assertEqual((self.target / 'train/labels/organicos/foto.txt').read_text(),
                         '1 0.5 0.5 0.2 0.2\n4 0.3 0.3 0.1 0.1\n')


if __name__ == '__main__':
    unittest.main()
