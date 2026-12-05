"""Evidence-derived manuscript, vector figures, editable TeX and inspected PDF source."""
import argparse
import json
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]


def load(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))


def main():
    p=argparse.ArgumentParser();p.add_argument('--campaign',required=True);p.add_argument('--improvements',required=True)
    p.add_argument('--reproduction',required=True);a=p.parse_args()
    campaign=load(a.campaign+'/summary.json');improvements=load(a.improvements+'/summary.json');reproduction=load(a.reproduction)
    if campaign['status']!='PASS' or improvements['status']!='PASS' or reproduction['status']!='PASS':raise ValueError('Evidence gates must pass before rendering the final paper')
    from reportlab.graphics import renderPDF,renderSVG
    from reportlab.lib import colors
    from paper_style import register_fonts, PAGE, MARGIN, WIDTH, NAVY, TEAL, MUTED, INK, LIGHT, PALE
    register_fonts()
    from paper_figures import diagram, admission_results
    figures={'FIGURE_ARCHITECTURE':(diagram('architecture'),'Figure 1. The toolkit relates three evidence layers. The model and its semantics are reviewed inputs; execution records do not certify those semantics.'),
             'FIGURE_PROTOCOL':(diagram('protocol'),'Figure 2. Invocation admission and the optional output-condition gate. A delivery witness is retained even when a functional condition rejects its output.'),
             'FIGURE_RESULTS':(admission_results(campaign['confusion']),'Figure 3. False admissions in the authored refusal subset. The counts describe these cases, not an estimated error rate for real applications.')}
    figdir=ROOT/'paper/figures';figdir.mkdir(exist_ok=True)
    for key,(drawing,caption) in figures.items():
        name=key.lower();renderPDF.drawToFile(drawing,str(figdir/(name+'.pdf')));renderSVG.drawToFile(drawing,str(figdir/(name+'.svg')))
    tables={
      'TABLE_CONTRACT':[['Object','Required interpretation'],['Mechanism','Name, operation, goal, frame, invariants, ports and reviewed source regions'],['Containment','Acyclic parent/child structure, separate from dependency edges'],['Dependency','Typed data/state/control edge with a stated condition; feedback allowed'],['Static binding','Relative file, qualified symbol, region, file hash and AST hash'],['Runtime claim','Per-invocation observations and projected artifact identity; never automatic semantics']],
      'TABLE_RESULTS':[['Evidence policy','TP','TN','FP','FN']]+[[name.replace('_',' ').capitalize(),*[str(campaign['confusion'][name][k]) for k in ('TP','TN','FP','FN')]] for name in ('declaration_only','aggregate_execution','invocation_scoped')],
      'TABLE_CHALLENGES':[['Controlled case','Expected delivery','Invocation decision']]+[[r['case'].replace('_',' '),'Admit' if r['expected_handoff'] else 'Refuse / open','Admit' if r['invocation_scoped'] else 'Refuse / open'] for r in campaign['challenges']],
      'TABLE_GUARDS':[['Improvement case','Observed result']]+[[r['case'].replace('_',' '),'Accepted' if r['accepted'] else r['reason'].replace('_',' ').capitalize()+(' + onward use blocked' if r['quarantine_blocked'] else '')] for r in improvements['guards']],
      'TABLE_REPRODUCTION':[['Check','Recorded outcome'],['Public workflows',f"{len(campaign['workflows'])} cases; all expected outputs and delivery obligations satisfied"],['Guarded public workflows',f"{len(improvements['workflows'])} cases; all declared output conditions satisfied"],['Clean artifact replay',reproduction['interpretation']],['Randomness','Session identities only; case inputs and expected outputs fixed'],['Functional truth boundary','Expected values and predicates are supplied; no discovered oracle']]}
    ref_order=['murphy1995','archunit','prov2013','otel','unittest','packaging','networkx']
    refs={r['id']:r for r in load('paper/references.json')}
    reference_lines=[f"[{i}] {refs[key]['authors']}. {refs[key]['title']}. {refs[key]['venue']}. {refs[key]['year']}. {refs[key]['url']}" for i,key in enumerate(ref_order,1)]
    template=(ROOT/'paper/manuscript.md.in').read_text(encoding='utf-8')
    template=template.replace('Research manuscript | 5 December 2026','Kevin T.N | Epistemologist\n\nResearch manuscript | 5 December 2026')
    for key,table in tables.items():
        if key=='TABLE_RESULTS':
            assert [int(x) for x in table[1][1:]]==[4,0,11,0] and [int(x) for x in table[2][1:]]==[4,4,7,0] and [int(x) for x in table[3][1:]]==[4,11,0,0]
    assert len(campaign['workflows'])==24 and len(improvements['workflows'])==24
    md=template
    for key,table in tables.items():
        rendered='| '+' | '.join(table[0])+' |\n| '+' | '.join('---' for _ in table[0])+' |\n'+'\n'.join('| '+' | '.join(row)+' |' for row in table[1:])
        md=md.replace('[['+key+']]',rendered)
    for key,(_,caption) in figures.items():md=md.replace('[['+key+']]',f'![{caption}](figures/{key.lower()}.svg)\n\n{caption}')
    md=md.replace('[[REFERENCES]]','\n\n'.join(reference_lines)).replace('[[PAGE]]','')
    (ROOT/'paper/manuscript.md').write_text(md,encoding='utf-8')
    # A conventional editable LaTeX representation; the delivered PDF uses ReportLab.
    def tex_escape(s):
        return ''.join({'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}.get(c,c) for c in s)
    latex=[r'\documentclass[10pt,a4paper]{article}',r'\usepackage{fontspec}',r'\setmainfont{Georgia}',r'\setsansfont{Arial}',r'\usepackage[margin=50pt,top=59pt,bottom=53pt]{geometry}',r'\usepackage{graphicx,hyperref,tabularx,xcolor}',r'\definecolor{navy}{HTML}{193449}',r'\definecolor{teal}{HTML}{087F83}',r'\hypersetup{colorlinks=true,urlcolor=teal}',
        r'\title{IPO System Mapping: A Source-Bound Toolkit for Architecture Mapping and Conformance Checking}',r'\author{Kevin T.N\\Epistemologist}',r'\date{5 December 2026}',r'\begin{document}\maketitle']
    for block in re.split(r'\n\s*\n',template):
        b=' '.join(block.strip().splitlines())
        if not b or b.startswith('# ') or b.startswith('## ') or b.startswith('Kevin T.N') or b.startswith('Research manuscript'):continue
        if b=='[[PAGE]]':continue
        if b.startswith('#### '):latex.append(r'\subsection*{'+tex_escape(b[5:])+'}');continue
        if b.startswith('### '):latex.append(r'\section*{'+tex_escape(b[4:])+'}');continue
        key=b[2:-2] if b.startswith('[[') and b.endswith(']]') else None
        if key in tables:
            table=tables[key];latex.append(r'\begin{center}\small\begin{tabularx}{\linewidth}{'+'X'*len(table[0])+'}'+r'\hline')
            latex += [' & '.join(tex_escape(v) for v in row)+r' \\' for row in table]
            latex.append(r'\hline\end{tabularx}\end{center}');continue
        if key in figures:
            latex.append(r'\begin{figure}[ht]\centering\includegraphics[width=\linewidth]{figures/'+key.lower()+r'.pdf}\caption{'+tex_escape(figures[key][1])+r'}\end{figure}');continue
        if key=='REFERENCES':latex += [tex_escape(line)+r'\par\medskip' for line in reference_lines];continue
        latex.append(tex_escape(b)+'\n')
    latex.append(r'\end{document}');(ROOT/'paper/manuscript.tex').write_text('\n'.join(latex),encoding='utf-8')
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Table,TableStyle,KeepTogether
    from reportlab.lib.styles import ParagraphStyle
    styles={
      'body':ParagraphStyle('body',fontName='Body',fontSize=10.1,leading=14.4,textColor=INK,spaceAfter=9.4,allowWidows=0,allowOrphans=0),
      'title':ParagraphStyle('title',fontName='Body-Bold',fontSize=31,leading=34,textColor=NAVY,spaceBefore=14,spaceAfter=15),
      'subtitle':ParagraphStyle('subtitle',fontName='Sans',fontSize=14.8,leading=19,textColor=TEAL,spaceAfter=17),
      'heading':ParagraphStyle('heading',fontName='Sans-Bold',fontSize=17,leading=22,textColor=NAVY,spaceBefore=5,spaceAfter=16,keepWithNext=True),
      'minor':ParagraphStyle('minor',fontName='Sans-Bold',fontSize=11.8,leading=15.5,textColor=NAVY,spaceBefore=5,spaceAfter=8,keepWithNext=True),
      'caption':ParagraphStyle('caption',fontName='Sans',fontSize=8,leading=10.7,textColor=MUTED,spaceAfter=10),
      'table':ParagraphStyle('table',fontName='Sans',fontSize=8.6,leading=11.7,textColor=INK),
      'tablehead':ParagraphStyle('tablehead',fontName='Sans-Bold',fontSize=8.6,leading=11.7,textColor=colors.white),
      'reference':ParagraphStyle('reference',fontName='Body',fontSize=9.1,leading=12.4,textColor=INK,spaceAfter=10)}
    styles['byline']=ParagraphStyle('byline',fontName='Body',fontSize=10.1,leading=14.4,textColor=INK,spaceAfter=9.4)
    story=[]
    for block in re.split(r'\n\s*\n',template):
        b=' '.join(block.strip().splitlines())
        if not b:continue
        if b=='[[PAGE]]':story.append(PageBreak());continue
        key=b[2:-2] if b.startswith('[[') and b.endswith(']]') else None
        if key in tables:
            table=tables[key];n=len(table[0]);widths=([WIDTH-240,60,60,60,60] if key=='TABLE_RESULTS' else [195,150,WIDTH-345] if n==3 else [160,WIDTH-160])
            t=Table([[Paragraph(escape(x),styles['tablehead' if i==0 else 'table']) for x in row] for i,row in enumerate(table)],colWidths=widths,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[PALE,colors.white]),('LINEBELOW',(0,-1),(-1,-1),.6,LIGHT),
                ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
                ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            captions={
                'TABLE_CONTRACT':'Table 1. Objects and their reviewed interpretation.',
                'TABLE_RESULTS':'Table 2. Authored admission cases. TP/TN: correct admission/refusal; FP/FN: incorrect admission/refusal.',
                'TABLE_CHALLENGES':'Table 3. Per-case delivery expectations and observed decisions.',
                'TABLE_GUARDS':'Table 4. Output-condition and source-envelope challenges.',
                'TABLE_REPRODUCTION':'Table 5. Reproduction scope and recorded outcomes.'}
            story.extend([KeepTogether([Paragraph(captions[key],styles['caption']),t]),Spacer(1,10)]);continue
        if key in figures:
            drawing,caption=figures[key];story.append(KeepTogether([drawing,Spacer(1,5),Paragraph(escape(caption),styles['caption'])]));continue
        if key=='REFERENCES':
            for line in reference_lines:
                rendered=re.sub(r'(https?://[^\s<>]+)',r'<link href="\1" color="#087f83">\1</link>',escape(line))
                story.append(Paragraph(rendered,styles['reference']))
            continue
        if b.startswith('#### '):style='minor';b=b[5:]
        elif b.startswith('### '):style='minor' if b=='### Abstract' else 'heading';b=b[4:]
        elif b.startswith('## '):style='subtitle';b=b[3:]
        elif b.startswith('# '):style='title';b=b[2:]
        elif b.startswith('Kevin T.N') or b.startswith('Research manuscript'):style='byline'
        else:style='body'
        body=escape(b);body=re.sub(r'`([^`]+)`',r'<font name="Sans" size="9">\1</font>',body);body=re.sub(r'\*([^*]+)\*',r'<i>\1</i>',body)
        # Italic font is explicitly registered, avoiding synthetic fallback.
        body=body.replace('<i>','<font name="Body-Italic">').replace('</i>','</font>')
        story.append(Paragraph(body,styles[style]))
    output=ROOT/'paper/ipo-system-mapping.pdf'
    def page(c,doc):
        c.saveState()
        c.setFillColor(TEAL);c.rect(MARGIN,PAGE[1]-32,20,3,fill=1,stroke=0)
        c.setFont('Sans-Bold',8);c.setFillColor(NAVY)
        c.drawString(MARGIN+28,PAGE[1]-31,'KEVIN T.N / EPISTEMOLOGIST')
        c.setFont('Sans',7.2);c.setFillColor(MUTED)
        c.drawRightString(PAGE[0]-MARGIN,PAGE[1]-31,'WORKING PAPER / DECEMBER 2026')
        c.setStrokeColor(LIGHT);c.line(MARGIN,40,PAGE[0]-MARGIN,40)
        c.drawString(MARGIN,27,'IPO SYSTEM MAPPING / ARCHITECTURE AND CONFORMANCE')
        c.drawRightString(PAGE[0]-MARGIN,27,f'{doc.page:02d}')
        c.restoreState()
    SimpleDocTemplate(str(output),pagesize=PAGE,leftMargin=MARGIN,rightMargin=MARGIN,topMargin=59,bottomMargin=53,
        title='IPO System Mapping: A Source-Bound Toolkit for Architecture Mapping and Conformance Checking',
        author='Kevin T.N',subject='Architecture mapping and finite-case conformance evidence').build(story,onFirstPage=page,onLaterPages=page)
    ledger={'campaign':a.campaign,'improvements':a.improvements,'reproduction':a.reproduction,
        'claims':[{'claim':'15 case confusion table','source':a.campaign+'/summary.json','field':'confusion'},
                  {'claim':'24 public workflows','source':a.campaign+'/summary.json','field':'workflows'},
                  {'claim':'Output guards and quarantine','source':a.improvements+'/summary.json','field':'guards'},
                  {'claim':'Guarded public workflows','source':a.improvements+'/summary.json','field':'workflows'},
                  {'claim':'Clean replay','source':a.reproduction}],
        'not_claimed':['Full architecture recovery','General semantic dependence','Novelty priority','Efficiency superiority','Independent replication','Venue acceptance']}
    (ROOT/'paper/claims.json').write_text(json.dumps(ledger,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'pdf':'paper/ipo-system-mapping.pdf','markdown':'paper/manuscript.md','latex':'paper/manuscript.tex'}))


if __name__=='__main__':main()
