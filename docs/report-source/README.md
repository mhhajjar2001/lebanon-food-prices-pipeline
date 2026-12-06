# Editable academic report sources

The files in this directory compile the eight-page [submission report](../Final_Report.pdf). The `figures` directory contains vector diagrams and calculation charts, plus two PNG crops from the live dashboard.

With Tectonic installed locally, run this command from this directory.

```powershell
tectonic --untrusted report.tex
```

The report PDF was compiled locally with Tectonic 0.17.0. Initial package downloads may require internet access. Once the packages are cached, `--only-cached` compiles without fetching packages. This compiler is separate from the pipeline’s Python environment.

## Template and content credits

The attached PDF matches the official preview byte for byte. The report uses Michael Jennings’s published *Academic Report Template* under CC BY 4.0. It retains the template's article typography, 2 cm margins, one-and-a-half line spacing, standalone title page, contents, lists of figures and tables, and front-matter and body numbering. LAU course information replaces the sample university graphic and supervisor. The original IEEE reference style uses the local BibTeX backend and follows the body within the eight-page limit. Code blocks and references are single-spaced. [Jennings template and licence](https://www.overleaf.com/latex/templates/academic-report-template/whgbbgqzncxb) · [Published preview](https://www.overleaf.com/latex/templates/academic-report-template/whgbbgqzncxb.pdf) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The [presentation PDF](../Final_Presentation.pdf) uses the Slidesgo *Formulating a Research Problem for University Students* template. Slide 15 retains the original credits. The editable deck with speaker notes is retained locally for rehearsal.
