%% apa7num.bst -- BibTeX style: numbered reference list [n], entries formatted in APA 7th edition.
%% Supports journal articles, conference papers (with editors/series), preprints (arXiv, Research Square)
%% and software. Entries are numbered in order of first citation (no sorting), as requested by the
%% supervisor on 19/12/2026: the first work cited in the text is [1]. Use with:
%%   \usepackage[numbers,sort&compress]{natbib}  \bibliographystyle{apa7num}  \bibliography{references}
%% Titles are converted to sentence case ("t"); protect proper nouns/acronyms with braces in the .bib.
%% Revised 19/12/2026: en-dash page ranges, editors "(Eds.)", series, arXiv/preprint/software descriptors,
%% citation-order numbering (the former alphabetical presort/SORT was removed).

ENTRY
  { archiveprefix author booktitle doi editor eprint howpublished journal note number pages publisher series title url volume year }
  {}
  { label }

INTEGERS { nameptr numnames }
STRINGS { s t }

FUNCTION {not} { { #0 } { #1 } if$ }
FUNCTION {and} { 'skip$ { pop$ #0 } if$ }
FUNCTION {field.or.null} { duplicate$ empty$ { pop$ "" } 'skip$ if$ }

FUNCTION {apa.name} { "{vv~}{ll}, {f.}{, jj}" format.name$ }

FUNCTION {format.authors}
{ author empty$
    { "" }
    { author 's :=
      s num.names$ 'numnames :=
      numnames #20 >
        { ""
          #1 'nameptr :=
          { nameptr #19 > not }
          { s nameptr apa.name * ", " *
            nameptr #1 + 'nameptr := }
          while$
          "\ldots{} " * s numnames apa.name *
        }
        { ""
          #1 'nameptr :=
          { nameptr numnames > not }
          { nameptr #1 >
              { numnames nameptr =
                  { ", \& " * }
                  { ", " * }
                if$ }
              'skip$
            if$
            s nameptr apa.name *
            nameptr #1 + 'nameptr := }
          while$
        }
      if$
    }
  if$
}

%% Editors in a chapter/proceedings reference: "A. B. Last, C. Last, \& D. Last (Eds.), "
FUNCTION {format.editors}
{ editor empty$
    { "" }
    { editor 's :=
      s num.names$ 'numnames :=
      ""
      #1 'nameptr :=
      { nameptr numnames > not }
      { nameptr #1 >
          { numnames nameptr =
              { numnames #2 =
                  { " \& " * }
                  { ", \& " * }
                if$ }
              { ", " * }
            if$ }
          'skip$
        if$
        s nameptr "{f.~}{vv~}{ll}{, jj}" format.name$ *
        nameptr #1 + 'nameptr := }
      while$
      numnames #1 >
        { " (Eds.), " * }
        { " (Ed.), " * }
      if$
    }
  if$
}

%% Page ranges: a single hyphen becomes an en dash ("--").
FUNCTION {n.dashify}
{ 't :=
  ""
  { t empty$ not }
  { t #1 #1 substring$ "-" =
      { t #1 #2 substring$ "--" = not
          { "--" *
            t #2 global.max$ substring$ 't := }
          { { t #1 #1 substring$ "-" = }
            { "-" *
              t #2 global.max$ substring$ 't := }
            while$ }
        if$ }
      { t #1 #1 substring$ *
        t #2 global.max$ substring$ 't := }
    if$ }
  while$
}

FUNCTION {format.pages}
{ pages empty$ { "" } { pages n.dashify } if$ }

FUNCTION {format.title}
{ title empty$ { "" } { title "t" change.case$ add.period$ } if$ }

FUNCTION {format.link}
{ doi empty$
    { url empty$ { "" } { " \url{" url * "}" * } if$ }
    { " \url{https://doi.org/" doi * "}" * }
  if$
}

FUNCTION {head.noTitle}
{ format.authors " (" * year * "). " * }

FUNCTION {head}
{ head.noTitle format.title * }

FUNCTION {output.bibitem}
{ newline$
  "\bibitem{" cite$ * "}" * write$ newline$
}

%% Author. (Year). Title. Journal, Volume(Issue), pages. https://doi.org/...
FUNCTION {article}
{ output.bibitem
  head " \textit{" * journal * "}" *
  volume empty$ 'skip$ { ", \textit{" * volume * "}" * } if$
  number empty$ 'skip$ { "(" * number * ")" * } if$
  pages empty$ 'skip$ { ", " * format.pages * } if$
  "." * format.link *
  write$ newline$
}

%% Author. (Year). Title. In E. Editor (Eds.), Proceedings (Series, Vol. n, pp. x--y). Publisher. https://doi.org/...
FUNCTION {inproceedings}
{ output.bibitem
  head " In " * format.editors * "\textit{" * booktitle * "}" *
  series empty$
    { "" }
    { series
      volume empty$ 'skip$ { ", Vol.~" * volume * } if$ }
    if$
  's :=
  series empty$
    { volume empty$ 'skip$ { "Vol.~" volume * 's := } if$ }
    'skip$
  if$
  pages empty$
    'skip$
    { s empty$
        { "pp.~" format.pages * 's := }
        { s ", pp.~" * format.pages * 's := }
      if$ }
  if$
  s empty$ 'skip$ { " (" * s * ")" * } if$
  "." *
  publisher empty$ 'skip$ { " " * publisher * "." * } if$
  format.link *
  write$ newline$
}

%% Preprint:  Author. (Year). Title (arXiv:id). arXiv. https://doi.org/...
%%            Author. (Year). Title [Preprint]. Research Square. https://doi.org/...
%% Software:  Author. (Year). Title [Computer software]. GitHub. https://...
FUNCTION {misc}
{ output.bibitem
  head.noTitle "\textit{" * title "t" change.case$ * "}" *
  eprint empty$ 'skip$ { " (" * archiveprefix * ":" * eprint * ")" * } if$
  note empty$ 'skip$ { " [" * note * "]" * } if$
  "." *
  howpublished empty$
    { eprint empty$ 'skip$ { " " * archiveprefix * "." * } if$ }
    { " " * howpublished add.period$ * }
  if$
  format.link *
  write$ newline$
}

FUNCTION {default.type} { misc }

READ

FUNCTION {begin.bib}
{ "\begin{thebibliography}{99}" write$ newline$ }

EXECUTE {begin.bib}

ITERATE {call.type$}

FUNCTION {end.bib}
{ newline$ "\end{thebibliography}" write$ newline$ }

EXECUTE {end.bib}
