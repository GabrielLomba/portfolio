"""Builds the site from the resume, so the two never disagree.

python3 build.py <resume.docx> <resume.pdf> <when the resume was last changed>

The words come from the resume, the design from template.html. index.html is generated: never edit it."""
import html, pathlib, re, shutil, sys, xml.etree.ElementTree as xml, zipfile

ROOT = pathlib.Path(__file__).resolve().parent
PDF = 'Resume_Gabriel_Costa.pdf'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
NEEDED = ('Summary', 'Skills', 'Work Experience', 'Education')
LINKS = {'Bright Data': 'https://brightdata.com/', 'CAEd': 'https://institucional.caeddigital.net/', 'Stefanini': 'https://stefanini.com/pt-br'}


class ResumeError(Exception):
    pass


class Paragraph:
    def __init__(self, node):
        style = node.find(f'{W}pPr/{W}pStyle')
        self.level = {'Heading3': 3, 'Heading4': 4}.get(style.get(f'{W}val') if style is not None else None)
        self.bullet = node.find(f'{W}pPr/{W}numPr') is not None
        runs = [(self.is_bold(run), ''.join('\n' if part.tag == f'{W}br' else part.text or '' for part in run if part.tag in (f'{W}t', f'{W}br'))) for run in node.iter(f'{W}r')]
        self.bold, self.rest = (self.clean(''.join(text for bold, text in runs if bold == wanted)) for wanted in (True, False))
        self.text = self.clean(''.join(text for _, text in runs))

    @staticmethod
    def is_bold(run):
        bold = run.find(f'{W}rPr/{W}b')
        return bold is not None and bold.get(f'{W}val', '1') not in ('0', 'false')

    @staticmethod
    def clean(text):
        return text.replace('​', '').strip()


def read(path):
    """Returns the name and the sections, each with its paragraphs, in the order of the resume."""
    with zipfile.ZipFile(path) as file:
        body = xml.fromstring(file.read('word/document.xml'))
    paragraphs = [paragraph for node in body.iter(f'{W}p') if (paragraph := Paragraph(node)).text]
    name, sections, current = paragraphs[0].text.splitlines()[0].strip(), {}, None
    for paragraph, following in zip(paragraphs, [*paragraphs[1:], None]):
        # "Projects" is written like a job title, but a job title is followed by the company and not by a list
        if paragraph.level == 3 or paragraph.level == 4 and following and following.bullet:
            current = sections.setdefault(paragraph.text, [])
        elif current is not None:
            current.append(paragraph)
    if missing := [needed for needed in NEEDED if not sections.get(needed)]:
        raise ResumeError(f'not found in the resume, or empty: {", ".join(missing)}')
    return name, sections


def skills(paragraph):
    """"Core: Node.js, AWS (EC2, S3)" is the group Core with two skills."""
    group, _, names = paragraph.text.partition(':')
    return group.strip(), [name.strip() for name in re.split(r',(?![^(]*\))', names)]


def named(paragraph):
    """The bold start of a line, linked when it is a known company, and the rest of it."""
    name, rest = html.escape(paragraph.bold), html.escape(re.sub(r'^[–—-]\s*', '', paragraph.rest))
    if paragraph.bold in LINKS:
        name = f'<a href="{LINKS[paragraph.bold]}" class="text-blue-600 hover:text-blue-800">{name}</a>'
    return name, rest


def content(paragraphs):
    parts, bullets = [], []

    def close_list():
        if bullets:
            parts.append('<ul class="mt-3 list-disc pl-5 space-y-2 text-gray-600">' + ''.join(f'<li>{item}</li>' for item in bullets) + '</ul>')
            bullets.clear()
    for paragraph in paragraphs:
        name, rest = named(paragraph)
        if paragraph.bullet:
            bullets.append(f'<span class="font-semibold text-gray-900">{name}</span>{" – " if rest else ""}{rest}' if name else html.escape(paragraph.text))
            continue
        close_list()
        if paragraph.level:
            parts.append(f'<h3 class="mt-10 first:mt-0 text-xl font-semibold text-gray-900">{html.escape(paragraph.text)}</h3>')
        else:
            parts.append(f'<p class="text-gray-600"><span class="font-semibold text-gray-900">{name}</span>{" – " if name and rest else ""}{rest}</p>')
    close_list()
    return '\n'.join(parts)


def anchor(title):
    return re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')


def build(resume, version):
    name, sections = read(resume)
    groups = [skills(paragraph) for paragraph in sections['Skills']]
    role = next(paragraph.text for paragraph in sections['Work Experience'] if paragraph.level)
    shown = {title: paragraphs for title, paragraphs in sections.items() if title not in ('Summary', 'Skills')}
    pill = lambda skill: f'<span class="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">{html.escape(skill)}</span>'
    values = {
        'VERSION': html.escape(version), 'NAME': html.escape(name), 'PDF': PDF,
        'ROLE': html.escape(role), 'CORE': html.escape(', '.join(groups[0][1][:3])),
        'SUMMARY': '\n'.join(f'<p class="text-lg text-gray-600">{html.escape(paragraph.text)}</p>' for paragraph in sections['Summary']),
        'SKILLS': '\n'.join(f'<div><h3 class="font-semibold text-gray-900 mb-2">{html.escape(group)}</h3><div class="flex flex-wrap gap-2">{"".join(map(pill, names))}</div></div>' for group, names in groups),
        'MENU': '\n'.join(f'<a href="#{anchor(title)}" class="text-gray-600 hover:text-gray-900">{html.escape(title)}</a>' for title in shown),
        'SECTIONS': '\n'.join(f'<section id="{anchor(title)}" class="py-14 px-4 scroll-mt-16 odd:bg-white"><div class="max-w-5xl mx-auto"><h2 class="text-3xl font-bold text-gray-900 mb-8">{html.escape(title)}</h2>\n<div class="border-l-4 border-blue-600 pl-6">{content(paragraphs)}</div></div></section>' for title, paragraphs in shown.items()),
    }
    return re.sub(r'\{\{(\w+)\}\}', lambda match: values[match[1]], (ROOT / 'template.html').read_text())


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    page = build(sys.argv[1], sys.argv[3])
    (ROOT / 'index.html').write_text(page)
    shutil.copyfile(sys.argv[2], ROOT / PDF)
    print('Built index.html and', PDF)
