"""Feedback creates review drafts only. Conversation history keeps the original prediction."""
import re
from typing import Literal

from ..knowledge.schemas import EntryRead, Variant
from ..knowledge.service import normalize
from .prediction import Prediction, key


Action = Literal["correct", "correction", "alternative", "skip"]


def revised(prediction: Prediction, action: Action, note: str | None):
    """Return a proposed edit or an instruction to collect more information."""
    data = prediction.content.model_copy(deep=True)
    if action == "correct":
        return data
    if action == "skip":
        return None
    if not note:
        return None
    query = normalize(note).replace("’", "'")
    gender = re.search(r"\b(female|male|women|men|girls|boys) speakers?\b", query)
    if gender:
        data.attributes["speaker_gender"] = "Female" if gender[1] in ("female", "women", "girls") else "Male"
        return data
    if action == "alternative":
        spelling = re.search(r"\bboth (?:spellings|forms|versions)\b", query)
        if spelling:
            forms = re.split(r"\s+both (?:spellings|forms|versions)", note, flags=re.I)[0].rstrip(" .,")
            pairs = re.split(r"\s+(?:and|or)\s+|\s*/\s*", forms)
            if len(pairs) != 2:
                return None
            note = next((part for part in pairs if key(part) != key(data.text)), "")
        if not note.strip() or key(note) == key(data.text) or len(data.variants) >= 20:
            return None
        if any(key(v.text) == key(note) for v in data.variants):
            return None
        if re.search(r"\b(?:is correct|english meaning|won'?t come|doesn'?t come)\b|[=;?]", note, re.I):
            return None
        data.variants.append(Variant(kind="spelling" if spelling else "expression", text=note.strip(),
                                     script=data.script, meaning=data.meaning))
        return data
    if re.search(r"\b(?:remove|drop|omit|delete) (?:the )?first word\b", query):
        words = data.text.split(maxsplit=1)
        if len(words) != 2:
            return None
        data.text = words[1]
        return data
    # An English explanation after a clause boundary is never a second target form.
    clauses = re.split(r"\.{2,}|[;\n]|(?<=\.)\s+", note)
    for clause in clauses:
        match = re.fullmatch(r"\s*(.+?)\s+(?:is|would be)\s+(?:correct|right)\s*[.!]?\s*", clause, re.I)
        if not match:
            continue
        proposed = match[1].strip(" '\"“”")
        if not proposed or normalize(proposed) in ("this", "it", "that", "the first one"):
            continue
        data.text = proposed
        for part in clauses:
            gloss = re.fullmatch(r"\s*(.+?)\s*=\s*(?:the )?english meaning\s*[.!]?\s*", part, re.I)
            if gloss:
                data.meaning = gloss[1].strip()
        return data
    if re.search(r"\b(?:won'?t come|doesn'?t come|shouldn'?t be|not needed|only by|only for|"
                 r"english meaning|wrong|incorrect|remove|drop|omit|delete|correct|instead)\b", query):
        return None
    if any(ch in note for ch in ("=", "?", ";", "\n")) or key(note) == key(data.meaning or ""):
        return None
    data.text = note.strip()
    return data


def correction_target(prediction: Prediction, entries: list[EntryRead]):
    if prediction.origin != "retrieved":
        return None
    reference = prediction.references[0]
    return next((e for e in entries if e.id == reference.entry_id and e.revision.number == reference.revision), None)


def chosen(predictions: list[Prediction], text: str, focus):
    if not predictions:
        return None
    group = [p for p in predictions if p.message_index == predictions[-1].message_index]
    if focus:
        return next((p for p in predictions if p.id == focus), None)
    ordinal = re.search(r"\b(?:number|sentence|prediction|option|#)\s*(\d+)\b", normalize(text))
    if ordinal and 1 <= int(ordinal[1]) <= len(group):
        return group[int(ordinal[1]) - 1]
    matches = [p for p in group if normalize(p.content.text) in normalize(text)]
    if len(matches) == 1:
        return matches[0]
    # Corrections often omit part of the original wording but retain the English gloss.
    gloss = re.search(r"([^.;\n]+?)\s*=\s*(?:the )?english meaning", normalize(text))
    if gloss:
        matches = [p for p in group if key(p.content.meaning or "") == key(gloss[1])]
        if len(matches) == 1:
            return matches[0]
    return group[0] if len(group) == 1 else None
