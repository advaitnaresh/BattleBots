"""Build the illustrated, one-page BattleBots final-project abstract."""
from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT.parent / 'BattleBots_Final_Project_Abstract_AJ4700.pdf'
SOURCE = ROOT / 'abstract.md'
HERO = ROOT / 'arena_hero.png'
ROBOTS = ROOT / 'robot_concepts.png'
W, H = 612, 792
LEFT, RIGHT = 44, 568
INK = colors.HexColor('#172234')
MUTED = colors.HexColor('#596579')
ORANGE = colors.HexColor('#F58B2B')
BLUE = colors.HexColor('#48A3D8')
DARK = colors.HexColor('#101A2A')
PANEL = colors.HexColor('#1D2B40')
LINE = colors.HexColor('#DCE2E9')

pdfmetrics.registerFont(TTFont('ImpactCustom', '/System/Library/Fonts/Supplemental/Impact.ttf'))
pdfmetrics.registerFont(TTFont('DINCondensed', '/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'))
pdfmetrics.registerFont(TTFont('ArialCustom', '/System/Library/Fonts/Supplemental/Arial.ttf'))
pdfmetrics.registerFont(TTFont('ArialBoldCustom', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
pdfmetrics.registerFontFamily('ArialCustom', normal='ArialCustom', bold='ArialBoldCustom')


def inline_bold(text):
    """Convert the source's small set of Markdown bold spans to PDF text."""
    parts = re.split(r'(\*\*.*?\*\*)', text)
    return ''.join(f'<b>{escape(part[2:-2])}</b>' if part.startswith('**')
                   else escape(part) for part in parts)


def label(c, x, y, s, size=8, font='Helvetica', color=INK):
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawString(x, y, s)


def right_label(c, x, y, s, size=8, font='Helvetica', color=INK):
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawRightString(x, y, s)


def center_label(c, x, y, s, size=8, font='Helvetica', color=INK):
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawCentredString(x, y, s)


def concept(c):
    x, y, w, h = 28, 50, 556, 145
    c.setFillColor(DARK)
    c.roundRect(x, y, w, h, 10, fill=1, stroke=0)
    label(c, 43, 176, 'VISUAL CONCEPT', 10, 'DINCondensed', ORANGE)
    right_label(c, 568, 177, 'ORIGINAL ART - ILLUSTRATIVE ONLY', 7.5, color=colors.HexColor('#C0CBD7'))
    c.setStrokeColor(colors.HexColor('#35455B'))
    c.setLineWidth(.8)
    c.line(333, 64, 333, 166)

    # Three original robot archetypes, supplied as a transparent strip.
    c.drawImage(ImageReader(str(ROBOTS)), 43, 69, width=278, height=92.7,
                mask='auto', preserveAspectRatio=True)
    for cx, name in [(89, 'VERTICAL SPINNER'), (180, 'FLIPPER'), (272, 'HAMMER')]:
        center_label(c, cx, 58, name, 7.5, 'DINCondensed', colors.HexColor('#ECF3FA'))

    label(c, 348, 158, 'MATCHUP MATRIX', 10, 'DINCondensed', colors.white)
    label(c, 348, 143, 'Keep every category visible; outline selection', 7.6,
          'ArialCustom', colors.HexColor('#D1DBE5'))
    mx, my, cell_w, cell_h, gap = 370, 88, 32, 15, 4
    for row in range(3):
        label(c, 349, my + (2-row)*(cell_h+gap) + 4, ('V', 'F', 'H')[row], 7.5,
              'ArialCustom', colors.HexColor('#D1DBE5'))
        for col in range(3):
            xx = mx + col*(cell_w+gap)
            yy = my + (2-row)*(cell_h+gap)
            c.setFillColor(colors.HexColor('#2D4059'))
            c.setStrokeColor(colors.white if (row, col)==(1, 2) else colors.HexColor('#53667E'))
            c.setLineWidth(1.2 if (row, col)==(1, 2) else .5)
            c.roundRect(xx, yy, cell_w, cell_h, 2, fill=1, stroke=1)
            center_label(c, xx+cell_w/2, yy+4, 'n' if row != col else '-', 7.4,
                         color=colors.HexColor('#E6EDF4'))
    label(c, 503, 119, 'n = fights', 7.6, 'ArialCustom', colors.HexColor('#D1DBE5'))
    label(c, 503, 105, 'outlined = selected', 7.2, 'ArialCustom', colors.HexColor('#D1DBE5'))

    label(c, 348, 73, 'LINKED BRACKET + KO TIME', 9, 'DINCondensed', colors.white)
    c.setStrokeColor(colors.HexColor('#91A4BA'))
    c.setLineWidth(.7)
    c.line(349, 60, 388, 60)
    c.line(349, 55, 388, 55)
    c.line(388, 55, 388, 60)
    c.line(388, 57.5, 419, 57.5)
    c.line(431, 58, 558, 58)
    for px, color in [(447, ORANGE), (479, ORANGE), (517, BLUE), (549, ORANGE)]:
        c.setFillColor(color)
        c.circle(px, 58, 2.7, fill=1, stroke=0)


def main():
    raw = SOURCE.read_text(encoding='utf-8')
    body = raw.split('**Information Visualization - Final Project Abstract**', 1)[1].split('**Data sources:**', 1)[0].strip()
    paragraphs = [p.strip() for p in body.strip().split('\n\n') if p.strip()]
    words = len(body.split())
    if not 150 <= words <= 300:
        raise ValueError(f'Abstract must be 150-300 words, got {words}')
    for path in (HERO, ROBOTS):
        if not path.exists():
            raise FileNotFoundError(path)

    c = canvas.Canvas(str(OUTPUT), pagesize=(W, H), pageCompression=1)
    c.setTitle('Inside the BattleBox - Final Project Abstract')
    c.setAuthor('Advait Jishnani')
    c.setSubject('Information Visualization final project proposal')

    c.setFillColor(DARK)
    c.rect(0, 580, W, 212, fill=1, stroke=0)
    # The illustration keeps its natural aspect ratio in the right-hand pane.
    c.drawImage(ImageReader(str(HERO)), 236, 580, width=376, height=212,
                preserveAspectRatio=True, mask='auto')
    c.setFillColor(DARK)
    c.rect(0, 580, 240, 212, fill=1, stroke=0)
    c.setFillColor(ORANGE)
    c.rect(0, 580, W, 3, fill=1, stroke=0)
    label(c, 34, 767, 'FINAL PROJECT ABSTRACT', 9, 'ArialCustom', ORANGE)
    label(c, 34, 747, 'ADVAIT JISHNANI  |  AJ4700', 8.3, 'ArialCustom', colors.white)
    label(c, 34, 700, 'INSIDE THE', 27, 'ImpactCustom', colors.white)
    label(c, 34, 659, 'BATTLEBOX', 43, 'ImpactCustom', colors.white)
    label(c, 34, 640, 'MAIN QUESTION', 9, 'ArialCustom', ORANGE)
    label(c, 34, 618, 'Which weapon types win', 13.2, 'Helvetica-Bold', colors.white)
    label(c, 34, 603, 'and score knockouts', 13.2, 'Helvetica-Bold', colors.white)
    label(c, 34, 588, 'most often?', 13.2, 'Helvetica-Bold', colors.white)

    # Larger text on solid white; the image never runs behind the abstract.
    c.setFillColor(colors.white)
    c.rect(0, 199, W, 381, fill=1, stroke=0)
    label(c, LEFT, 560, 'THE ABSTRACT', 10.5, 'DINCondensed', ORANGE)
    right_label(c, RIGHT, 560, f'{words} WORDS', 9, 'ArialCustom', MUTED)
    c.setStrokeColor(LINE)
    c.setLineWidth(.7)
    c.line(LEFT, 549, RIGHT, 549)
    style = ParagraphStyle('abstract', fontName='ArialCustom', fontSize=11.6,
                           leading=16.5, textColor=INK)
    cursor = 538
    for p in paragraphs:
        para = Paragraph(inline_bold(p), style)
        _, height = para.wrap(RIGHT - LEFT, 450)
        cursor -= height
        para.drawOn(c, LEFT, cursor)
        cursor -= 8
    if cursor < 202:
        raise ValueError(f'Abstract overlaps concept area (bottom {cursor:.1f})')

    c.setFillColor(colors.white)
    c.rect(0, 0, W, 199, fill=1, stroke=0)
    concept(c)
    label(c, 44, 34, 'Sources: battlebots.com/robots/  |  battlebots.com/bracket/  (official)',
          7.5, 'ArialCustom', MUTED)
    c.linkURL('https://battlebots.com/robots/', (88, 31, 209, 45), relative=0)
    c.linkURL('https://battlebots.com/bracket/', (230, 31, 357, 45), relative=0)
    label(c, 44, 17, 'NYU  |  Information Visualization', 7.5, 'ArialCustom', MUTED)
    right_label(c, 568, 17, '1 / 1', 7.5, 'ArialCustom', MUTED)
    c.showPage()
    c.save()
    print(f'Created {OUTPUT}; {words} abstract words; abstract bottom {cursor:.1f}')


if __name__ == '__main__':
    main()
