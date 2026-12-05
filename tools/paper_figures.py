"""Editable working-paper research figures; geometry encodes evidence, not decoration."""
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Group
from reportlab.lib.colors import white
from paper_style import NAVY as black, TEAL, MUTED as GRAY, PALE as LIGHT, LIGHT as RULE, register_fonts


def diagram(kind):
    register_fonts()
    d = Drawing(486, 208 if kind == 'architecture' else 222)

    def text(x, y, value, size=9, bold=False, anchor='middle', gray=False):
        d.add(String(x, y, value, fontName='Sans-Bold' if bold else 'Sans',
                     fontSize=size, textAnchor=anchor, fillColor=GRAY if gray else black))

    def line(x, y, xx, yy, dash=False):
        d.add(Line(x, y, xx, yy, strokeColor=GRAY if dash else TEAL,
                   strokeWidth=.7, strokeDashArray=[3, 2] if dash else None))

    def arrow(x, y, xx, yy, dash=False):
        line(x, y, xx, yy, dash)
        if xx == x:
            base=yy+4 if yy<y else yy-4
            points=[xx, yy, xx-2.4, base, xx+2.4, base]
        else:
            base=xx-4 if xx>x else xx+4
            points=[xx, yy, base, yy-2.4, base, yy+2.4]
        d.add(Polygon(points, fillColor=TEAL, strokeColor=None))

    def box(x, y, w, h, label, sub=None, shade=False):
        d.add(Rect(x,y,w,h,rx=3,fillColor=LIGHT if shade else white,strokeColor=RULE,strokeWidth=.8))
        text(x+w/2,y+h/2+(3 if sub else -3),label,9.5,True)
        if sub:text(x+w/2,y+8,sub,8)

    if kind=='architecture':
        for x, title in [(78,'(a) Reviewed architecture'),(243,'(b) Source binding'),(408,'(c) Observed execution')]:
            text(x,196,title,9.3,True)
        # Containment and delivery are visibly different relations.
        box(57,158,42,20,'P')
        line(78,158,78,149);line(32,149,124,149)
        line(32,149,32,138);line(124,149,124,138)
        box(11,118,42,20,'P1');box(103,118,42,20,'P2')
        arrow(53,128,103,128);text(78,135,'data',7.5)
        text(78,100,'Meaning / frame / ports',8.5)
        # A source document with two selected regions, not a full semantic map.
        d.add(Rect(190,116,106,62,fillColor=white,strokeColor=black,strokeWidth=.7))
        text(199,166,'module.py',8,anchor='start')
        for y,length in [(156,78),(148,56),(140,71),(132,48),(124,65)]:
            if y in (148,140):d.add(Rect(195,y-2,96,7,fillColor=LIGHT,strokeColor=None))
            line(201,y,201+length,y)
        text(243,100,'Regions + source hashes',8.5)
        # Artifact identity bridges two concrete calls.
        box(350,151,46,24,'call i');box(423,151,46,24,'call j')
        arrow(396,163,423,163)
        text(410,173,'a',8)
        line(373,151,373,125);line(446,151,446,125)
        d.add(Rect(351,116,117,16,fillColor=LIGHT,strokeColor=None))
        text(409,121,'producer / argument / consumer',7.5)
        text(408,100,'Trace + artifact records',8.5)
        for x in (78,243,408):arrow(x,91,x,70)
        d.add(Rect(4,42,478,28,fillColor=LIGHT,strokeColor=black,strokeWidth=.7))
        text(243,52,'Delivery admission + optional output conditions',10,True)
        for x,label in [(78,'Delivery witnessed'),(243,'Output checked on case'),(408,'Open / refused evidence')]:
            arrow(x,42,x,25);text(x,12,label,9)
    else:
        text(0,211,'(a) Invocation-scoped delivery',10,True,anchor='start')
        text(243,192,'Reviewed map + unchanged source envelope',8.5,gray=True)
        line(44,184,442,184,True)
        for x in (48,290):line(x,184,x,173,True)
        box(0,133,96,40,'Producer i','completed call')
        # Distinct artifact representation keeps this from reading as four generic stages.
        d.add(Polygon([122,133,207,133,216,173,131,173],fillColor=LIGHT,strokeColor=black,strokeWidth=.7))
        text(169,156,'Artifact a',9.5,True);text(169,143,'identity + value',8)
        box(242,133,96,40,'Consumer j','bound argument')
        box(371,133,115,40,'Delivery record','i / a / j')
        arrow(96,153,126,153);arrow(212,153,242,153);arrow(338,153,371,153)
        text(110,177,'return',7.5);text(226,177,'bind',7.5);text(354,177,'complete',7.5)
        text(0,105,'(b) Optional functional gate',10,True,anchor='start')
        arrow(290,133,290,88);text(299,116,'output',8,anchor='start')
        # Explicit pass/fail branches; the delivery record above is not erased.
        d.add(Polygon([290,88,328,66,290,44,252,66],fillColor=white,strokeColor=black,strokeWidth=.7))
        text(290,68,'Condition',8.5,True);text(290,57,'holds?',8)
        box(110,46,105,40,'Quarantine','onward use blocked',True)
        box(371,46,115,40,'Release','checked on this case')
        arrow(252,66,215,66);text(233,74,'fail',8)
        arrow(328,66,371,66);text(349,74,'pass',8)
        text(290,27,'Source-bound predicate + expected value + frame',8.5)
        text(243,6,'Delivery is retained independently of the functional result.',9)
    # Preserve a real margin around strokes in standalone PDF/SVG exports.
    out=Drawing(486,d.height)
    group=Group(*d.contents);group.translate(4,4);group.scale(478/486,478/486)
    out.add(group)
    return out


def admission_results(confusion):
    """Absolute counts from the saved campaign; never a population accuracy plot."""
    register_fonts()
    d = Drawing(486, 153)
    d.add(String(0, 140, 'Unsupported admissions among 11 refusal cases',
                 fontName='Sans-Bold', fontSize=10, fillColor=black))
    labels = [('declaration_only', 'Declaration only'),
              ('aggregate_execution', 'Aggregate execution'),
              ('invocation_scoped', 'Invocation scoped')]
    for i, (key, label) in enumerate(labels):
        y = 104 - i * 32
        count = confusion[key]['FP']
        d.add(String(0, y + 5, label, fontName='Sans', fontSize=9, fillColor=black))
        d.add(Rect(145, y, 302, 19, fillColor=LIGHT, strokeColor=None))
        if count:
            d.add(Rect(145, y, 302 * count / 11, 19, fillColor=TEAL, strokeColor=None))
        else:
            d.add(Line(145, y, 145, y + 19, strokeColor=TEAL, strokeWidth=1.2))
        d.add(String(460, y + 5, str(count), fontName='Sans-Bold', fontSize=9, fillColor=black))
    d.add(String(0, 12, 'All three policies also admit the four positive cases. Fixed, authored cases only.',
                 fontName='Sans', fontSize=8, fillColor=GRAY))
    return d
