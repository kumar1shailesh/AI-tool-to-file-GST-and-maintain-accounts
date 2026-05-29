# Citation corpus — extending and verifying

The QA engine refuses to answer when the citation plugin returns nothing.
That guarantee is only as good as the corpus.

## Layout

Each source is a JSONL file under `data/citations/`. One section per line:

```json
{
  "source_id":     "cgst_act",
  "section_id":    "16",
  "section_title": "Eligibility and conditions for taking input tax credit",
  "text":          "Every registered person shall, subject to ..."
}
```

Sources are registered in [configs/citation_sources.yaml](../configs/citation_sources.yaml).
The bundled corpus covers:

| Source | File | Coverage |
| --- | --- | --- |
| CGST Act, 2017 | `gst_sections.jsonl` | Sections 7, 9, 16, 17, 22, 24, 31, 37, 39, 50, 73 |
| IGST Act, 2017 | `igst_sections.jsonl` | Sections 5, 7, 12, 16 |
| Income-tax Act, 1961 | `income_tax_sections.jsonl` | Sections 2(31), 5, 80C, 80D, 87A, 139, 194Q, 234A |
| Companies Act, 2013 | `companies_act_sections.jsonl` | Sections 128, 129, 133, 137, 139, 185 |

This is **illustrative only** — extend with the sections your firm uses
most. Pair every addition with a manual verification pass: open the
Bare Act, copy the exact statutory language, no summarisation.

## How to add a section

1. Append a JSON line to the right `.jsonl` file.
2. Set `text` to the exact statutory wording. Do not paraphrase.
3. Keep `section_id` short and machine-readable
   (e.g. `"16"`, `"80C"`, `"2(31)"`).

## Retrieval algorithm

`local_corpus_plugin.py` runs a BM25-lite token overlap between the
question and the concatenation of `section_title + text`. Tokens are
words of length ≥ 3. The plugin returns hits sorted by overlap score.

This is intentionally simple and deterministic — no embedding model, no
network, no surprise drift. If you need recall on paraphrased questions,
write a sibling plugin that uses `sentence-transformers` and register it
under the same `citation` category.

## Verifying answers

Every accepted QA response includes a `citations[]` array. Each entry
gives the source id, section id, and the exact statutory snippet used to
ground the answer. Treat any answer **without** a citation as untrusted
output — it should never reach a CA's certification.
