# Portfolio

https://gabriellomba.netlify.app/

The Google Doc "Resume Gabriel Costa" is the only place where the words are edited. The page and the PDF are built from it, so they cannot disagree.

## Update the site

1. Export the Doc as Word and as PDF (File > Download).
2. `python3 build.py <resume.docx> <resume.pdf> <when the Doc was last changed>`
3. Look at `index.html` in a browser, then commit it with the PDF.

The Word file is never committed. The page leaves out the phone number, but the PDF has it.

- `template.html`: the design, photo and links. Edit this to change the look, then build again.
- `index.html`: generated, never edit it. Its `resume-version` tells which version of the Doc it shows.
- `build.py`: a new section in the Doc gets its own section and menu entry. A missing Summary, Skills, Work Experience or Education stops the build.

Needs Python 3.12, nothing else. Tests: `python3 test_build.py`.
