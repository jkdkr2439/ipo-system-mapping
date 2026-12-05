"""Shared working-paper typography and palette; fonts are locally supplied."""
import os
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

PAGE = (595.276, 841.89)
MARGIN = 50
WIDTH = PAGE[0] - 2 * MARGIN
NAVY = HexColor('#193449')
TEAL = HexColor('#087f83')
MUTED = HexColor('#637680')
INK = HexColor('#26333b')
LIGHT = HexColor('#e0eaed')
PALE = HexColor('#f0f6f6')


def register_fonts():
    directory = (Path(os.environ['ISM_FONT_DIR']) if os.environ.get('ISM_FONT_DIR')
                 else Path(os.environ.get('WINDIR', '/nonexistent')) / 'Fonts')
    families = {'Body': ('georgia', 'georgiab', 'georgiai', 'georgiaz'),
                'Sans': ('arial', 'arialbd', 'ariali', 'arialbi')}
    suffixes = ('', '-Bold', '-Italic', '-BoldItalic')
    missing = [stem + '.ttf' for stems in families.values() for stem in stems
               if not (directory / (stem + '.ttf')).is_file()]
    if missing:
        raise RuntimeError('Install Georgia/Arial or set ISM_FONT_DIR; missing: ' + ', '.join(missing))
    for family, stems in families.items():
        for suffix, stem in zip(suffixes, stems):
            pdfmetrics.registerFont(TTFont(family + suffix, str(directory / (stem + '.ttf'))))
        pdfmetrics.registerFontFamily(family, normal=family, bold=family + '-Bold',
                                     italic=family + '-Italic', boldItalic=family + '-BoldItalic')
