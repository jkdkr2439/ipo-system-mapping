# Working-paper design specification

The manuscript follows the author-requested Discovery Mechanisms working-paper style. Its visual tokens
were checked against the reference PDF and renderer. No scientific results or prose from that paper are
imported into this study. The public specification is self-contained; it needs no reference-project path.

## Page and typography

A4 portrait (595.276 x 841.89 pt); 50 pt horizontal margins, 59 pt top and 53 pt bottom.
Georgia body: 10.1 pt / 14.4 pt leading, 9.4 pt paragraph space, left aligned.
Georgia Bold title: 31 / 34 pt, left aligned. Arial subtitle: 14.8 / 19 pt.
Arial Bold section headings: 17 / 22 pt; minor headings: 11.8 / 15.5 pt.
Arial captions: 8 / 10.7 pt; Georgia references: 9.1 / 12.4 pt.
The running header identifies author and working-paper status. The footer carries a short paper title,
a light rule and a two-digit page number. Manual page breaks keep figures and evidence tables coherent.

## Palette and tables

Navy #193449; teal #087F83; body ink #26333B; muted text #637680;
light rules #E0EAED; pale panels #F0F6F6. Color supports hierarchy, never a result available only by color.
Tables use white Arial Bold header text on navy, alternating pale/white rows, no vertical rules,
8 pt horizontal and 6 pt vertical cell padding. Table text is 8.6 / 11.7 pt.

## Figures and claim boundaries

Editable vector sources are in `tools/paper_figures.py`; palette and font registration are shared through
`tools/paper_style.py`. PDF figures embed font subsets; SVG labels remain editable text. PNG files are
previews of the corresponding vector PDF. No third-party diagram artwork is redistributed.

Figure 1 distinguishes reviewed process hierarchy, source regions and concrete invocations. Their links
feed evidence admission, not automatic semantic recovery. Figure 2 separates delivery from the supplied
functional gate: failed output is quarantined while its delivery evidence remains. Arrows denote declared
or implemented relationships, not physical causality. Figure 3 reads false-admission counts directly from
the saved campaign; its denominator is the eleven authored refusal cases, not a population estimate.

## Fonts and rebuilding

Install ReportLab and locally supply `georgia.ttf`, `georgiab.ttf`, `georgiai.ttf`, `georgiaz.ttf`,
`arial.ttf`, `arialbd.ttf`, `ariali.ttf`, `arialbi.ttf`. Windows uses its system font directory;
other systems can set `ISM_FONT_DIR`. Font files are not bundled. The builder fails explicitly when a
required face is missing rather than silently changing typography. The editable TeX uses fontspec and
requires XeLaTeX/LuaLaTeX with Georgia/Arial; it is an alternative source, not a pixel-identical PDF engine.

Run the build command in the artifact README. Use Poppler `pdftoppm -singlefile -png` on each standalone
figure PDF to refresh PNG previews. Render every manuscript page and inspect labels, arrows, table rows,
page breaks, reference links, headers and footers. Regeneration is not visual approval: the release review
must bind the actual PDF hash and every page-render hash. Historical experimental evidence is immutable.
