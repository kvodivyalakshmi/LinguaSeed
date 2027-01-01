"""Portable LinguaSeed reader. Copy this file alone and use Python 3.11+."""
import argparse
import hashlib
import io
import json
import re
import stat
import struct
import unicodedata
import uuid
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

FORMAT = "linguaseed.language-pack"
SCHEMA = "1.0.0"
KINDS = ("vocabulary", "sentences", "grammar")
TABLES = (*KINDS, "alternative_forms")
FILES = {"manifest.json", "README.md", "LICENSE.txt", *(name + ".json" for name in TABLES)}
MAX_UPLOAD = 4 * 1024 * 1024
MAX_MEMBER = 4 * 1024 * 1024
MAX_TOTAL = 12 * 1024 * 1024
MAX_ENTRIES = 10000
VERSION = r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}"
LICENCES = {
    "private": "Private use only. Ask the rights holder before sharing.",
    "permission": "Sharing requires the rights holder’s permission.",
    "CC-BY-4.0": "Creative Commons Attribution 4.0 International\nhttps://creativecommons.org/licenses/by/4.0/",
}


class PackError(ValueError):
    """An archive failed validation."""


def require(condition, message):
    if not condition:
        raise PackError(message)


def normal(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field.")
    return obj


def text(value, limit=2000):
    require(isinstance(value, str) and value.strip() and len(value) <= limit, "Missing or invalid text field.")
    require(not any(unicodedata.category(c) in {"Cs", "Cc"} and c not in "\n\r\t" for c in value),
            "Invalid Unicode or control character.")


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional),
            "Missing or unsupported JSON fields.")


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value),
            "Invalid portable entry identifier.")


def manifest_check(m):
    fields(m, {"format", "schema_version", "pack_id", "version", "created_at", "language", "counts",
               "licence", "checksums"}, {"author", "attribution"})
    require(m["format"] == FORMAT and m["schema_version"] == SCHEMA, "Unsupported pack format or schema version.")
    require(isinstance(m["pack_id"], str) and str(uuid.UUID(m["pack_id"])) == m["pack_id"], "Invalid pack identifier.")
    require(isinstance(m["version"], str) and re.fullmatch(VERSION, m["version"]), "Invalid pack version.")
    require(isinstance(m["created_at"], str) and re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", m["created_at"]), "Expected a UTC timestamp.")
    datetime.fromisoformat(m["created_at"])
    require(m["licence"] in LICENCES, "Unsupported licence.")
    for key in ("author", "attribution"):
        if key in m:
            text(m[key], 120)
    fields(m["counts"], TABLES)
    require(all(type(n) is int and n >= 0 for n in m["counts"].values()), "Invalid entry counts.")
    require(sum(m["counts"][k] for k in KINDS) <= MAX_ENTRIES, "Too many entries.")
    fields(m["checksums"], FILES - {"manifest.json"})
    language = m["language"]
    fields(language, {"name", "scripts"}, {"native_name", "code"})
    text(language["name"], 120)
    require(any(c.isalnum() for c in normal(language["name"])), "Invalid language name.")
    if "native_name" in language:
        text(language["native_name"], 120)
    if "code" in language:
        text(language["code"], 63)
        require(re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", language["code"]), "Invalid language code.")
    scripts = language["scripts"]
    require(isinstance(scripts, list) and 1 <= len(scripts) <= 16, "Invalid writing scripts.")
    for script in scripts:
        text(script, 80)
    require(len({normal(s) for s in scripts}) == len(scripts), "Repeated writing script.")


def entry_check(entry, kind, scripts):
    optional = {"meaning", "category", "pronunciation", "context", "formality", "dialect", "explanation",
                "pattern", "exceptions", "notes", "author", "attribution", "licence", "additional_meanings", "examples", "attributes"}
    fields(entry, {"id", "text", "script", "meaning_language"}, optional)
    identifier(entry["id"])
    require(entry["script"] in scripts, "Unknown entry script.")
    for name, value in entry.items():
        if name not in {"examples", "attributes", "additional_meanings"}:
            text(value, 80 if name in {"script", "meaning_language"} else
                 120 if name in {"category", "formality", "dialect", "author", "attribution", "licence"} else 2000)
    if kind == "grammar":
        require("category" in entry and "explanation" in entry, "Grammar needs a category and explanation.")
    else:
        require("meaning" in entry, "A word or sentence needs a meaning.")
    for key, expected in (("examples", list), ("attributes", dict), ("additional_meanings", list)):
        items = entry.get(key, expected())
        require(isinstance(items, expected) and len(items) <= 20, "Invalid or excessive entry details.")
    extra = entry.get("additional_meanings", [])
    require(not extra or kind == "vocabulary", "Only vocabulary accepts additional meanings.")
    for item in extra:
        text(item)
    meanings = [entry.get("meaning", ""), *extra]
    require(len({normal(s) for s in meanings}) == len(meanings), "Repeated meaning.")
    attributes = entry.get("attributes", {})
    for key, value in attributes.items():
        text(key, 80)
        text(value, 120)
    require(len({normal(k) for k in attributes}) == len(attributes), "Repeated attribute.")
    for example in entry.get("examples", []):
        fields(example, {"text", "meaning", "script"})
        text(example["text"])
        text(example["meaning"])
        require(example["script"] in scripts, "Unknown example script.")


def validate(m, tables):
    manifest_check(m)
    scripts = m["language"]["scripts"]
    entries = {}
    for name in TABLES:
        require(isinstance(tables[name], list) and len(tables[name]) == m["counts"][name],
                "Manifest counts do not match the archive.")
    for kind in KINDS:
        for entry in tables[kind]:
            entry_check(entry, kind, scripts)
            require(entry["id"] not in entries, "Duplicate entry identifier.")
            entries[entry["id"]] = entry
    seen = set()
    counts = {}
    for form in tables["alternative_forms"]:
        fields(form, {"entry_id", "kind", "text", "script"}, {"meaning"})
        identifier(form["entry_id"])
        parent = entries.get(form["entry_id"])
        require(parent, "Alternative form references an unknown entry.")
        require(form["kind"] in ("spelling", "expression", "transliteration", "synonym", "inflection"),
                "Unsupported alternative form.")
        text(form["text"])
        if "meaning" in form:
            text(form["meaning"])
        require(form["script"] in scripts, "Unknown alternative script.")
        same = parent["script"] == form["script"]
        require(not (same and form["kind"] == "transliteration" or not same and form["kind"] == "spelling"),
                "Alternative type and script disagree.")
        identity = (form["entry_id"], form["kind"], form["script"], normal(form["text"]), normal(form.get("meaning", "")))
        require(identity not in seen, "Repeated alternative form.")
        seen.add(identity)
        counts[form["entry_id"]] = counts.get(form["entry_id"], 0) + 1
        require(counts[form["entry_id"]] <= 20, "Too many alternative forms.")


def read_archive(data, *, max_total=MAX_TOTAL):
    require(len(data) <= MAX_UPLOAD, "The ZIP exceeds 4 MiB.")
    require(data.startswith(b"PK\x03\x04"), "Choose a valid ZIP language pack.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        names = [member.orig_filename for member in members]
        require(all(member.filename == member.orig_filename for member in members), "Unsafe ZIP path.")
        require(len(set(names)) == len(names), "Duplicate ZIP member.")
        require(set(names) == FILES, "Expected exactly seven named files at the ZIP root.")
        require(sum(member.file_size for member in members) <= min(max_total, MAX_TOTAL),
                "Uncompressed pack exceeds the size limit.")
        files = {}
        for member in members:
            require(not member.flag_bits & 1 and not stat.S_ISLNK(member.external_attr >> 16)
                    and member.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "Unsupported ZIP member.")
            require(member.file_size <= MAX_MEMBER and member.file_size <= 100 * max(1, member.compress_size),
                    "ZIP member is too large or excessively compressed.")
            with archive.open(member) as stream:
                raw = stream.read(min(member.file_size, MAX_MEMBER) + 1)
                require(len(raw) == member.file_size, "Invalid ZIP size.")
                files[member.filename] = raw
    return files


class LanguagePack:
    def __init__(self, manifest, tables):
        self.manifest = manifest
        self.language = manifest["language"]
        self.vocabulary = tables["vocabulary"]
        self.sentences = tables["sentences"]
        self.grammar = tables["grammar"]
        self.alternative_forms = tables["alternative_forms"]

    def lookup(self, term):
        key = normal(term)
        ids = {f["entry_id"] for f in self.alternative_forms if normal(f["text"]) == key}
        return [entry for entry in self.vocabulary if entry["id"] in ids or normal(entry["text"]) == key]

    def examples(self, term):
        key = normal(term)
        return [entry for entry in self.sentences if key in normal(entry["text"])]


def load(source, *, max_total=MAX_TOTAL, max_entries=MAX_ENTRIES):
    """Validate a path or ZIP bytes without extracting files to disk."""
    try:
        if isinstance(source, bytes):
            data = source
        else:
            with Path(source).open("rb") as file:
                data = file.read(MAX_UPLOAD + 1)
        files = read_archive(data, max_total=max_total)
        decoded = {name: value.decode("utf-8") for name, value in files.items()}
        for name in ("README.md", "LICENSE.txt"):
            text(decoded[name], MAX_MEMBER)
        objects = {name: json.loads(value, object_pairs_hook=unique_object)
                   for name, value in decoded.items() if name.endswith(".json")}
        manifest = objects["manifest.json"]
        tables = {name: objects[name + ".json"] for name in TABLES}
        validate(manifest, tables)
        require(sum(manifest["counts"][k] for k in KINDS) <= max_entries, "Too many lessons for this workspace.")
        for name, checksum in manifest["checksums"].items():
            require(hashlib.sha256(files[name]).hexdigest() == checksum, "File checksum mismatch.")
        credits = "\n".join(manifest[key] for key in ("author", "attribution") if key in manifest)
        expected = LICENCES[manifest["licence"]] + "\n" + credits + "\n"
        require(decoded["LICENSE.txt"] == expected, "Licence text does not match.")
        return LanguagePack(manifest, tables)
    except PackError:
        raise
    except (ValueError, TypeError, KeyError, OverflowError, RuntimeError, OSError, EOFError,
            zipfile.BadZipFile, struct.error, zlib.error) as error:
        raise PackError("Invalid ZIP, JSON, Unicode or manifest data.") from error


def main():
    parser = argparse.ArgumentParser(description="Inspect a portable LinguaSeed ZIP.")
    parser.add_argument("pack")
    parser.add_argument("--word", help="Look up an exact spelling or alternative")
    args = parser.parse_args()
    try:
        pack = load(args.pack)
    except PackError as error:
        parser.error(str(error))
    result = {"language": pack.language, "version": pack.manifest["version"], "counts": pack.manifest["counts"],
              "vocabulary": pack.lookup(args.word) if args.word else pack.vocabulary,
              "sentences": pack.examples(args.word) if args.word else pack.sentences, "grammar": pack.grammar}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
