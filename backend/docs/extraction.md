# Extraction

`math_book_reader/extraction/` turns a PDF into pages, a TOC and located headings. It does
no database access; `LibraryService` persists the result.

## Steps (`extract_book`)
1. **Open and metadata.** PyMuPDF opens the PDF from bytes. Title falls back to
   the file name; authors are split on `;` or `,`.
2. **TOC.** `doc.get_toc()` entries up to `max_toc_depth` (default 3) become
   `TOCEntry` items with a `parent_index`. No TOC (or none within the depth)
   means `toc_status = none` and no extractions.
3. **Pages.** Each page becomes numbered, non-blank lines with a normalized
   vertical position.
4. **Headers and footers.** Repeating text in the top and bottom page zones,
   sampled over the first pages, is flagged and excluded from content.
5. **Heading location.** For each TOC entry, lines on the expected page (and
   the pages either side) are compared to the heading with sentence-embedding
   cosine similarity after normalizing numbering and punctuation. The best
   line at or above `min_heading_confidence` (default 0.6) is the heading's
   position.
6. **Content ranges.** A heading's text runs until the next heading at the same
   or a higher level (inclusive nesting), so a chapter contains its sections.

## Outcomes
`toc_status` is `embedded` when headings were located, `unmatched` when a TOC
exists but nothing matched, and `none` without a TOC. `headings_located` over
`toc_entry_count` is the coverage shown in the catalog. TOC entries with no
match show as missing in the book viewer.

## Settings
`MATH_BOOK_READER_HEADING_MODEL`, `MATH_BOOK_READER_MAX_TOC_DEPTH`, `MATH_BOOK_READER_MIN_HEADING_CONFIDENCE`,
`MATH_BOOK_READER_SEARCH_ADJACENT_PAGES` and the header and footer ratios in `config.py`.
