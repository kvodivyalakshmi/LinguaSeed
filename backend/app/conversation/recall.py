"""Read-only recall over the selected language's eligible current revisions."""
import re
from typing import NamedTuple

from ..knowledge.schemas import EntryRead, Kind
from ..knowledge.service import normalize


LABELS = {Kind.VOCABULARY: "words", Kind.SENTENCES: "sentences", Kind.GRAMMAR: "grammar rules"}


def matching_words(entries: list[EntryRead], word: str) -> list[EntryRead]:
    matches = []
    for entry in entries:
        if entry.kind != Kind.VOCABULARY:
            continue
        rev = entry.revision
        forms = [rev.text, *(variant.text for variant in rev.variants)]
        if normalize(word) in map(normalize, forms):
            matches.append(entry)
    return matches


def lookup(entries: list[EntryRead], word: str) -> str:
    return describe(matching_words(entries, word), word)


def describe(entries: list[EntryRead], word: str) -> str:
    matches = []
    for entry in entries:
        rev = entry.revision
        context = f" ({rev.context})" if rev.context else ""
        variants = [v for v in rev.variants if normalize(v.text) == normalize(word)]
        if normalize(rev.text) == normalize(word) or any(not v.meaning for v in variants):
            meanings = ", ".join([rev.meaning, *rev.additional_meanings])
            matches.append(f"{rev.text} means {meanings}{context}.")
        for variant in variants:
            if variant.meaning:
                matches.append(f"{variant.text} means {variant.meaning}{context}.")
    return "\n".join(dict.fromkeys(matches)) or "I don’t have a confirmed meaning for that word yet."


def summary(entries: list[EntryRead], kind: Kind | None = None, count_only: bool = False) -> str:
    groups = []
    for key, label in LABELS.items():
        if kind and kind != key:
            continue
        revisions = [entry.revision for entry in entries if entry.kind == key]
        title = f"{len(revisions)} {label if len(revisions) != 1 else label[:-1]}"
        if count_only or not revisions:
            groups.append(title)
            continue
        items = [f"• {rev.text} — {rev.explanation if key == Kind.GRAMMAR else rev.meaning}"
                 for rev in revisions]
        groups.append("\n".join([title, *items]))
    if not entries and not count_only:
        return "I haven’t learned any confirmed lessons in this language yet."
    return "Here’s what you’ve confirmed so far.\n" + "\n\n".join(groups)


class Recall(NamedTuple):
    reply: str
    word: str | None = None


def recall(text: str, entries: list[EntryRead], last_word: str | None) -> Recall | None:
    """Match complete lookup requests, leaving qualified questions to semantic routing."""
    query = normalize(text).strip(" ?.!")
    query = re.sub(r"^(?:please |(?:can|could|would) you (?:please )?)", "", query)
    query = re.sub(r"(?:,? please| (?:right )?now| so far| currently| today)$", "", query)
    base = r"(?:in (?:the|my|our|your) (?:knowledge base|database|db))"
    query = re.sub(r" " + base + r"$", "", query)
    query = re.sub(r" (?:so far|currently|now)$", "", query)
    query = re.sub(r"\bare currently (available|saved|stored)\b", r"are \1", query)
    labels = {"words": Kind.VOCABULARY, "sentences": Kind.SENTENCES,
              "grammar rules": Kind.GRAMMAR, "rules": Kind.GRAMMAR}
    count = re.fullmatch(
        r"how many (?:confirmed |saved )?(words|sentences|grammar rules|rules|entries|lessons)"
        r"(?: are (?:available|saved|there|stored)| do (?:you|i|we) have| do you know|"
        r" have (?:i taught you|you (?:learned|learnt|saved|recorded))| (?:did i teach you|did you learn))?", query
    )
    if count:
        kind = labels.get(count[1])
        if kind:
            return Recall(summary(entries, kind, count_only=True))
        return Recall(f"{len(entries)} confirmed {'entry' if len(entries) == 1 else 'entries'}.")
    if re.fullmatch(r"what (?:have i taught you|have you learned|have you learnt|do you know|did i teach you)", query):
        return Recall(summary(entries))
    listed = re.fullmatch(
        r"(?:show(?: me)?|list|display|give me) (?:all )?(?:(?:my|the|our|your) )?"
        r"(?:confirmed |saved )?(words|vocabulary|sentences|grammar rules|rules|knowledge base|lessons|entries)", query
    )
    if listed:
        return Recall(summary(entries, labels.get(listed[1].replace("vocabulary", "words"))))
    known = re.fullmatch(r"(?:what|which) (words|sentences|grammar rules|rules) (?:do you know|have you learned|have i taught you)", query)
    if known:
        return Recall(summary(entries, labels[known[1]]))

    saved = re.fullmatch(r"(?:have you saved|did you save) (.+)|is (.+) saved", query)
    match = re.fullmatch(r"what does (.+?) mean|what(?: is|'s) the meaning of (.+)|(?:show|tell) me the meaning of (.+)", query)
    if not (match or saved):
        return None
    word = next(value for value in (saved or match).groups() if value)
    word = word.strip(" '\"“”‘’")
    if word in {"this word", "that word", "it", "this", "that", "the word"}:
        if not last_word:
            return Recall("Which word would you like me to look up?")
        word = last_word
    else:
        word = re.sub(r"^(?:the |a )?(?:saved )?word ", "", word).strip(" '\"“”‘’")
    matching = matching_words(entries, word)
    if not matching and len(word.split()) != 1:
        return None
    if saved:
        if matching:
            return Recall(f"Yes, “{word}” is in your confirmed vocabulary.", word)
        return Recall(f"I don’t have “{word}” in your confirmed vocabulary yet.", word)
    return Recall(describe(matching, word), word)
