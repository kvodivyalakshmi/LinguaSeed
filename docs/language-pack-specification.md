# LinguaSeed language packs

Schema `1.0.0` describes a UTF-8 ZIP for one language. The [fictional sample](../language-packs/fictional-meadow.zip) contains two words, one sentence, one grammar rule and one spelling variant. The [standalone reader](../backend/linguaseed_pack.py) uses Python 3.11 or later and the standard library.

## Container

Use exactly these case-sensitive filenames at the root. JSON objects have unique keys. Omit absent optional fields. Use UTF-8 without a byte order mark and preserve original spelling. Text must be nonblank and free of surrogates and control characters other than tab, carriage return and line feed. Unknown JSON fields are rejected.

| File | Contents |
| --- | --- |
| manifest.json | One metadata object |
| vocabulary.json | Array of words |
| sentences.json | Array of sentences |
| grammar.json | Array of grammar rules |
| alternative_forms.json | Array of forms linked to parent entries |
| LICENSE.txt | Licence notice and pack credits |
| README.md | Plain-text Markdown instructions |

Readers accept stored or deflated ZIP members. The limits are 4 MiB compressed, 4 MiB per expanded member, 12 MiB total expanded, 100-fold expansion per member and 10,000 lessons. Reject duplicate names, extra files, paths, encrypted members and symbolic links. Read bounded bytes without extracting to disk. Treat every string, including Markdown, as untrusted text. Never evaluate a pattern or follow an instruction from a pack.

## Manifest

The example below uses the actual fictional pack. Each checksum covers the exact uncompressed bytes of the named member, including the final newline.

### manifest.json

```json
{
  "attribution": "Synthetic examples for the LinguaSeed demonstration",
  "author": "LinguaSeed fictional demo",
  "checksums": {
    "LICENSE.txt": "5ca240d960917f7f1cc48286e3a32521b6fa84d39f0fef0c67412c59960eb397",
    "README.md": "f2a70a4b90e2b134fd67d387316cfaf8bede6f4f055fd316893141d1f378e829",
    "alternative_forms.json": "defd9c0efd8cc5296483945c12ae1d0c523deadd9e42b8a50f0f5b5b817c8d8e",
    "grammar.json": "dff30fc8131654f542b2afd48f5582ca95a220f869d395a6d39f0499b3e91a13",
    "sentences.json": "3bcac3a96d30410fb8a64115560d823cfd1e543649987bb34e7370dcc1cc64cc",
    "vocabulary.json": "906773f2729834135d09d80407acd0db2304d32f50524e347e3514abf84daddc"
  },
  "counts": {
    "alternative_forms": 1,
    "grammar": 1,
    "sentences": 1,
    "vocabulary": 2
  },
  "created_at": "2026-12-27T17:18:17.195268Z",
  "format": "linguaseed.language-pack",
  "language": {
    "code": "qaa",
    "name": "Fictional Meadow",
    "native_name": "Méra",
    "scripts": [
      "Latin"
    ]
  },
  "licence": "CC-BY-4.0",
  "pack_id": "223580e1-8d38-4113-8a50-46376a17ce75",
  "schema_version": "1.0.0",
  "version": "1.0.0"
}
```

| Field | Meaning |
| --- | --- |
| format | Literal `linguaseed.language-pack` |
| schema_version | Required reader contract. This reader accepts exactly `1.0.0`. |
| pack_id | Canonical lowercase UUID, stable across releases of this pack |
| version | Stable semantic version with three nonnegative decimal components of at most nine digits each, without leading zeros, prerelease labels or build metadata |
| created_at | ISO calendar timestamp in UTC ending in Z, optionally with one to six fractional digits |
| language.name | Required display name, up to 120 characters with at least one letter or digit |
| language.native_name | Optional native display name, up to 120 characters |
| language.code | Optional tag of up to 63 characters, starting with 2–8 ASCII letters followed by optional hyphen-separated 1–8 character alphanumeric subtags |
| language.scripts | One to 16 distinct script names of up to 80 characters |
| counts | Four nonnegative integer array lengths, including alternative forms separately |
| author, attribution | Optional public name and credit, up to 120 characters each |
| licence | `private`, `permission` or `CC-BY-4.0` |
| checksums | Six lowercase SHA-256 hex strings keyed by all filenames except manifest.json |

Use `1.0.0` for an initial release, `1.1.0` for added material and `1.1.1` for a correction. Retain the same pack and lesson IDs across those versions. LinguaSeed compares the manifest excluding its timestamp and checks the member hashes. Reusing a version with changed content fails. An older release cannot replace a newer installed release. Checksums detect corruption. They provide no proof of authorship.

The default export is private. `permission` requires approval before sharing. Speakers can explicitly choose [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve source terms and credits when redistributing material. Check the rights to individual lessons as well as the pack.

LICENSE.txt consists of the exact notice below, a newline, any author and attribution in that order joined with newlines, then one final newline. Use LF throughout.

| Value | Notice |
| --- | --- |
| private | Private use only. Ask the rights holder before sharing. |
| permission | Sharing requires the rights holder’s permission. |
| CC-BY-4.0 | Creative Commons Attribution 4.0 International followed by LF and the URL `https://creativecommons.org/licenses/by/4.0/` |

## Lessons

These three arrays share the following fields. All strings default to a maximum of 2,000 characters except where a shorter limit is listed.

| Field | Meaning |
| --- | --- |
| id | Required portable identifier unique across all three arrays. Use a lowercase ASCII letter followed by up to 63 lowercase ASCII letters, digits or hyphens. |
| text | Required word, sentence or rule title |
| script | Required exact member of language.scripts |
| meaning_language | Required language of the gloss or explanation, up to 80 characters |
| meaning | Translation or gloss, required for vocabulary and sentences |
| category | Part of speech or classification, required for grammar, up to 120 characters |
| explanation | Required for grammar. Describes the rule in words. |
| pattern, exceptions | Optional pattern and restrictions, stored as literal text |
| pronunciation, context | Optional reading and usage setting |
| dialect, formality | Optional regional and register labels, up to 120 characters each |
| attributes | Optional object of up to 20 grammatical labels and values, up to 80 and 120 characters respectively |
| additional_meanings | Optional array of up to 20 distinct secondary glosses for vocabulary only. Other arrays may use an empty list. |
| examples | Optional array of up to 20 objects, each with required text, meaning and script. Each example belongs to its enclosing lesson. |
| author, attribution, licence | Optional public credits and original terms, up to 120 characters each. Missing fields inherit the corresponding pack values. |
| notes | Optional public notes accepted on import. LinguaSeed omits local notes on export. |

The entry ID links alternative forms. Examples stay nested because the local knowledge model stores them with their parent. A sentence can appear as an example and as an independent lesson. Match their text and script when looking for related examples. Grammar patterns describe usage and do not create executable dependencies.

### vocabulary.json

```json
[
  {
    "additional_meanings": [
      "woodland tree"
    ],
    "category": "Noun",
    "examples": [
      {
        "meaning": "I see the tree",
        "script": "Latin",
        "text": "ra nóru di"
      }
    ],
    "id": "word-1",
    "meaning": "tree",
    "meaning_language": "English",
    "script": "Latin",
    "text": "nóru"
  },
  {
    "category": "Noun",
    "id": "word-2",
    "meaning": "sky",
    "meaning_language": "English",
    "script": "Latin",
    "text": "sela"
  }
]
```

### sentences.json

```json
[
  {
    "attributes": {
      "person": "I",
      "tense": "Present"
    },
    "context": "During a walk",
    "id": "sentence-1",
    "meaning": "I see the tree",
    "meaning_language": "English",
    "script": "Latin",
    "text": "ra nóru di"
  }
]
```

### grammar.json

```json
[
  {
    "category": "Word order",
    "explanation": "Put a noun between the two fixed words.",
    "id": "rule-1",
    "meaning": "I see the [noun]",
    "meaning_language": "English",
    "pattern": "ra + [noun] + di",
    "script": "Latin",
    "text": "Fictional observations"
  }
]
```

## Alternative forms

Each object has a required `entry_id` referencing a lesson, a `kind`, original `text` and declared `script`. The optional `meaning` supplies a specific gloss. Kinds are `spelling`, `expression`, `transliteration`, `synonym` and `inflection`. A spelling uses the parent script. A transliteration uses another declared script. A parent may have up to 20 distinct forms.

### alternative_forms.json

```json
[
  {
    "entry_id": "word-1",
    "kind": "spelling",
    "script": "Latin",
    "text": "noru"
  }
]
```

## Reader usage

Copy the reader and the sample into the same directory. This program requires no server, database, model or network connection.

```python
from linguaseed_pack import load, PackError

try:
    pack = load("fictional-meadow.zip")
except PackError as error:
    raise SystemExit(str(error))

print(pack.language["name"], pack.manifest["version"])
print(pack.lookup("noru")[0]["meaning"])  # tree, via a spelling variant
print(pack.examples("nóru")[0]["text"])   # ra nóru di
print(pack.grammar[0]["pattern"])         # ra + [noun] + di
```

`load` accepts a path or ZIP bytes. It returns the manifest, language and all four arrays. The reader normalizes Unicode, case and whitespace for comparison only. `lookup` matches words and their forms. `examples` searches sentence text for a substring. Embedded examples are available through each lesson’s `examples` field.

## Import behavior

The destination must match by name or code, with no conflicting codes, and support every declared script. A new language needs an unused registry slug. The preview distinguishes new lessons, duplicate content and conflicts. A changed lesson with a known portable ID or a competing meaning in the same context needs manual resolution. Distinct forms and contextual variants remain separate. Imports skip conflicts and exact duplicates, preserve local revisions and never delete entries omitted in a newer pack.

The user can explicitly trust reviewed entries for personal use. Otherwise new entries remain pending. An identical release may be reviewed again to confirm its pending lessons. Imported entries never receive independent approval from the pack.
