from pathlib import Path
import re, requests, html
from bs4 import BeautifulSoup
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

books=[
("humanismo/gil-vicente_auto-da-barca-do-inferno.pdf","Auto da Barca do Inferno","Gil Vicente","https://pt.wikisource.org/wiki/Auto_da_Barca_do_Inferno"),
("classicismo/luis-de-camoes_os-lusiadas.pdf","Os Lusíadas","Luís de Camões",3333),
("romantismo/jose-de-alencar_iracema.pdf","Iracema","José de Alencar",67740),
("romantismo/jose-de-alencar_senhora.pdf","Senhora","José de Alencar","https://pt.wikisource.org/wiki/Senhora"),
("realismo/machado-de-assis_dom-casmurro.pdf","Dom Casmurro","Machado de Assis",55752),
("realismo/machado-de-assis_memorias-postumas-de-bras-cubas.pdf","Memórias Póstumas de Brás Cubas","Machado de Assis",54829),
("realismo/machado-de-assis_quincas-borba.pdf","Quincas Borba","Machado de Assis",55682),
("realismo/raul-pompeia_o-ateneu.pdf","O Ateneu","Raul Pompeia",68541),
("realismo/eca-de-queiros_o-primo-basilio.pdf","O Primo Basílio","Eça de Queirós",42942),
("pre-modernismo/lima-barreto_triste-fim-de-policarpo-quaresma.pdf","Triste Fim de Policarpo Quaresma","Lima Barreto",67535)]
session=requests.Session()
session.headers['User-Agent']='BibliotecaVestibular/1.0 (educational public-domain archive)'
pdfmetrics.registerFont(TTFont('Serif','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'))
style=ParagraphStyle('texto',fontName='Serif',fontSize=10.5,leading=15,spaceAfter=7)
title=ParagraphStyle('titulo',parent=style,fontSize=22,leading=28,alignment=TA_CENTER,spaceAfter=20)
def get(url):
    r=session.get(url,timeout=60);r.raise_for_status();return r
def wiki(url,depth=0):
    soup=BeautifulSoup(get(url).text,'html.parser')
    root=soup.select_one('.mw-parser-output')
    if not root: raise ValueError('Página sem texto')
    for tag in root.select('table, .mw-editsection, .noprint, .reference, .reflist, style, script, .ws-noexport, .noexport'):
        tag.decompose()
    lines=root.get_text('\n',strip=True)
    links=[]
    from urllib.parse import urljoin,unquote
    base=unquote(url.split('/wiki/')[-1]).replace('_',' ')
    if depth<2:
        for a in root.select('a[href]'):
            href=urljoin(url,a['href'])
            if '/wiki/' not in href or '#' in href: continue
            dest=unquote(href.split('/wiki/')[-1]).replace('_',' ')
            if dest.startswith(base+'/') and href not in links: links.append(href)
    if links:
        return '\n\n'.join(wiki(link,depth+1) for link in links)
    return lines
def get_text(source):
    if isinstance(source,int):
        url=f'https://www.gutenberg.org/cache/epub/{source}/pg{source}.txt'
        r=get(url); raw=r.content.decode('utf-8-sig')
        start=re.search(r'^\*\*\* START OF .*?\*\*\*\s*$',raw,re.M)
        end=re.search(r'^\*\*\* END OF .*?\*\*\*\s*$',raw,re.M)
        if not start or not end: raise ValueError('Marcadores Gutenberg ausentes')
        return raw[start.end():end.start()].strip(),f'https://www.gutenberg.org/ebooks/{source}'
    return wiki(source),source
readme=Path('README.md')
doc=readme.read_text(encoding='utf-8')
success=[]; errors=[]
for path,name,author,source in books:
    try:
        text,url=get_text(source)
        if len(text)<12000: raise ValueError('Texto curto; revisar integralidade')
        story=[Paragraph(html.escape(name),title),Paragraph(html.escape(author),title),Paragraph('Fonte: '+html.escape(url),style),Spacer(1,20)]
        for block in re.split(r'\n\s*\n',text):
            block=block.strip()
            if not block: continue
            if name in ('Os Lusíadas','Auto da Barca do Inferno'):
                for line in block.splitlines():
                    if line.strip(): story.append(Paragraph(html.escape(line.strip()),style))
            else:
                story.append(Paragraph(html.escape(' '.join(block.split())),style))
        def footer(c,d):
            c.setFont('Serif',9);c.drawCentredString(A4[0]/2,30,str(d.page))
        p=Path(path);p.parent.mkdir(exist_ok=True)
        SimpleDocTemplate(str(p),pagesize=A4,title=name,author=author).build(story,onFirstPage=footer,onLaterPages=footer)
        for old in doc.splitlines():
            if old.startswith('| '+name+' |'):
                new=re.sub(r'\[Texto\]\([^)]+\)',f'[PDF]({path})',old)
                new=re.sub(r'\[Fonte\]\([^)]+\)',f'[Fonte]({url})',new)
                doc=doc.replace(old,new)
        success.append(name); print('OK',name,flush=True)
    except Exception as e:
        errors.append(name);print('FALHA',name,e,flush=True)
doc=doc.replace('Os PDFs ainda estão pendentes de importação. Consulte os textos nos acervos enquanto isso.',f'Acervo importado: {len(success)} de 10 PDFs. Links de texto indicam obras ainda pendentes.')
doc=doc.replace('Acervos previstos para obtenção dos textos originais (os PDFs ainda não foram importados).','Acervos utilizados ou previstos para obtenção dos textos originais. PDFs gerados a partir das transcrições digitais.')
doc=doc.replace('| Acervo |','| Arquivo / acervo |')
readme.write_text(doc,encoding='utf-8')
print('Importados:',success,'Pendentes:',errors)
