import pathlib, tempfile, unittest, zipfile
from build import ResumeError, build

HEADING = '<w:p><w:pPr><w:pStyle w:val="Heading{}"/></w:pPr><w:r><w:t>{}</w:t></w:r></w:p>'
BOLD, BULLET = '<w:r><w:rPr><w:b w:val="1"/></w:rPr><w:t>{}</w:t></w:r><w:r><w:t>{}</w:t></w:r>', '<w:pPr><w:numPr/></w:pPr>'


def line(bold, rest='', bullet=False):
    return f'<w:p>{BULLET if bullet else ""}{BOLD.format(bold, rest)}</w:p>'


def bullet(text):
    return f'<w:p>{BULLET}<w:r><w:t>{text}</w:t></w:r></w:p>'


RESUME = [
    '<w:p><w:r><w:t>Ada Lovelace</w:t><w:br/><w:t>+55 99 99999-0000</w:t></w:r></w:p>',
    HEADING.format(3, 'Summary'), '<w:p><w:r><w:t>Builds engines &amp; &lt;b&gt;notes&lt;/b&gt;.</w:t></w:r></w:p>',
    HEADING.format(3, 'Skills'), line('Core:', ' Node.js, AWS (EC2, S3)'),
    HEADING.format(3, 'Work Experience'), HEADING.format(4, 'Senior Engineer'), line('Bright Data', ' – Remote | 2019 – 2025'), bullet('Cut costs'),
    HEADING.format(4, 'Projects'), line('Engine', ' – Personal', bullet=True),
    HEADING.format(3, 'Education'), line('B.Sc. Maths'),
]


class BuildTest(unittest.TestCase):
    def page(self, paragraphs=RESUME):
        folder = pathlib.Path(tempfile.mkdtemp())
        with zipfile.ZipFile(folder / 'resume.docx', 'w') as file:
            file.writestr('word/document.xml', f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{"".join(paragraphs)}</w:body></w:document>')
        return build(folder / 'resume.docx', '2026-11-19T13:19:37Z')

    def test_everything_in_the_resume_is_on_the_page_except_the_phone(self):
        page = self.page()
        for text in ('Ada Lovelace', 'Node.js', 'AWS (EC2, S3)', 'Senior Engineer', 'Bright Data', 'Remote | 2019 – 2025', 'Cut costs', 'Engine', 'B.Sc. Maths'):
            self.assertIn(text, page)
        self.assertNotIn('99999-0000', page)

    def test_text_from_the_resume_cannot_add_html(self):
        self.assertIn('engines &amp; &lt;b&gt;notes&lt;/b&gt;', self.page())

    def test_each_section_is_in_the_menu_also_a_new_one(self):
        page = self.page(RESUME + [HEADING.format(3, 'Talks'), bullet('A talk')])
        for name in ('work-experience', 'projects', 'education', 'talks'):
            self.assertIn(f'href="#{name}"', page)
            self.assertIn(f'id="{name}"', page)

    def test_the_page_says_which_version_of_the_resume_it_shows(self):
        self.assertIn('<meta name="resume-version" content="2026-11-19T13:19:37Z">', self.page())

    def test_a_resume_without_a_needed_section_stops_the_build(self):
        with self.assertRaisesRegex(ResumeError, 'Skills'):
            self.page([part for part in RESUME if 'Skills' not in part])


if __name__ == '__main__':
    unittest.main()
