import unittest
import sys
from pathlib import Path
from textwrap import dedent

# Aggiungi la root al path per importare i moduli
sys.path.append(str(Path(__file__).parent.parent))

from meccanismo.core.utils import recover_lost_images, clean_markdown_artifacts, get_title_from_filename

class TestGregUtils(unittest.TestCase):

    def test_clean_markdown_artifacts(self):
        raw = dedent("""
            Testo normale.
            ***
            Altro testo.
            # INDICE
            - Cap 1
            - Cap 2
            ___
            Fine.
        """).strip()
        
        cleaned = clean_markdown_artifacts(raw)
        self.assertNotIn("***", cleaned)
        self.assertNotIn("___", cleaned)
        self.assertNotIn("# INDICE", cleaned)
        self.assertIn("Testo normale.", cleaned)

    def test_recover_lost_images(self):
        original = dedent("""
            Ecco un grafico:
            ![Grafico Vendite](media/sales.png)
            E una foto:
            ![Foto Team](media/team.jpg)
        """).strip()
        
        # L'AI ha rimosso la seconda immagine
        new_text = dedent("""
            Ecco il grafico delle vendite rivisto:
            ![Grafico Vendite Aggiornato](media/sales.png)
            Il team è fantastico.
        """).strip()
        
        recovered = recover_lost_images(original, new_text)
        
        # Verifica che la seconda immagine sia stata aggiunta in fondo
        self.assertIn("![Foto Team](media/team.jpg)", recovered)
        self.assertIn("Figure e Grafici di Riferimento", recovered)

    def test_get_title_from_filename(self):
        self.assertEqual(get_title_from_filename("01_il_mio_libro.docx"), "01 Il Mio Libro")
        self.assertEqual(get_title_from_filename("tesi-finale.pdf"), "Tesi Finale")

if __name__ == '__main__':
    unittest.main()