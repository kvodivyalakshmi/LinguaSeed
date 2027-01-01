import hashlib
import json
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from ..models import Language
from .models import Contribution, EntryRevision, GrammarAttribute, KnowledgeEntry, RevisionForm
from .repository import KnowledgeConflict, KnowledgeRepository
from .schemas import Confirmation, Correction, EntryRead, FormKind, Kind, KnowledgeInput, RevisionRead, Status


@dataclass(frozen=True)
class PackSource:
    pack_id: str
    version: str
    portable_id: str
    author: str | None
    attribution: str | None


class InvalidContribution(ValueError):
    pass


def normalize(text: str | None) -> str:
    return " ".join(unicodedata.normalize("NFKC", text or "").casefold().split())


def fingerprint(data: KnowledgeInput, kind: Kind) -> str:
    identity = [
        normalize(data.text), normalize(data.script), normalize(data.meaning_language),
        sorted({normalize(text) for text in [data.meaning, *data.additional_meanings] if text}),
        normalize(data.context), normalize(data.formality), normalize(data.dialect),
        sorted((normalize(key), normalize(value)) for key, value in data.attributes.items()),
        normalize(data.category),
    ]
    if kind == Kind.GRAMMAR:
        identity.extend([normalize(data.explanation), normalize(data.pattern), normalize(data.exceptions)])
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode("utf-8")).hexdigest()


def revision_read(revision: EntryRevision) -> RevisionRead:
    values = {
        name: getattr(revision, name)
        for name in KnowledgeInput.model_fields
        if name not in {"source", "attributes", "variants", "additional_meanings", "examples"}
    }
    return RevisionRead(
        **values,
        id=revision.id,
        number=revision.number,
        status=revision.status,
        confirmed_at=revision.confirmed_at,
        superseded_from_status=revision.superseded_from_status,
        previous_revision_id=revision.previous_revision_id,
        correction_reason=revision.correction_reason,
        created_at=revision.created_at,
        source={
            name: getattr(revision.contribution, name)
            for name in (
                "source_type", "contributor_ref", "source_name", "source_url", "licence",
                "dataset_version", "original_imported_value", "import_batch_ref",
            )
        },
        attributes={attribute.key: attribute.value for attribute in revision.attributes},
        additional_meanings=[form.text for form in revision.forms if form.kind == "meaning"],
        examples=[
            {"text": form.text, "script": form.script, "meaning": form.meaning}
            for form in revision.forms if form.kind == "example"
        ],
        variants=[
            {"kind": form.kind, "text": form.text, "script": form.script, "meaning": form.meaning}
            for form in revision.forms if form.kind not in {"meaning", "example"}
        ],
    )


def entry_read(entry: KnowledgeEntry, revision: EntryRevision) -> EntryRead:
    return EntryRead(
        id=entry.id, language_id=entry.language_id, kind=entry.kind,
        created_at=entry.created_at, updated_at=entry.updated_at, revision=revision_read(revision),
    )


class KnowledgeService:
    def __init__(self, repository: KnowledgeRepository, *, source_type: str = "manual_form"):
        self.source_type = source_type
        self.repository = repository

    def create(self, language: Language, kind: Kind, data: KnowledgeInput, *,
               pack: PackSource | None = None, trusted: bool = False, batch_id: str | None = None) -> EntryRead:
        data = self.validate(language, kind, data)
        now = datetime.now(UTC).isoformat()
        entry = KnowledgeEntry(
            id=str(uuid4()), language_id=language.id, kind=kind, fingerprint=fingerprint(data, kind),
            current_revision=1, created_at=now, updated_at=now,
        )
        revision = self._revision(entry, data, now)
        if batch_id:
            revision.contribution.import_batch_ref = batch_id
        if pack:
            revision.contribution.source_type = "language_pack"
            revision.contribution.import_batch_ref = pack.pack_id
            revision.contribution.dataset_version = pack.version
            revision.contribution.original_imported_value = json.dumps({
                "portable_id": pack.portable_id, "author": pack.author, "attribution": pack.attribution,
            }, ensure_ascii=False)
            if not trusted:
                revision.status = Status.PENDING
                revision.confirmed_at = None
        self.repository.add(entry, revision)
        return entry_read(entry, revision)

    def correct(self, language: Language, kind: Kind, entry, previous, data: Correction) -> EntryRead:
        if previous.number != data.expected_revision:
            raise KnowledgeConflict("This entry has changed. Reload it before saving a correction.")
        data = self.validate(language, kind, data)
        revision = self._revision(entry, data, datetime.now(UTC).isoformat(), previous)
        self.repository.correct(entry, previous, revision, fingerprint(data, kind))
        return entry_read(entry, revision)

    def confirm(self, entry: KnowledgeEntry, revision: EntryRevision, data: Confirmation) -> EntryRead:
        if revision.number != data.expected_revision:
            raise KnowledgeConflict("This entry has changed. Reload it before confirming.")
        self.repository.confirm(entry, revision, datetime.now(UTC).isoformat())
        return entry_read(entry, revision)

    def eligible_for_ai(self, language_id: str, kind: Kind | None = None) -> list[EntryRead]:
        return [entry_read(*row) for row in self.repository.eligible_for_ai(language_id, kind)]

    @staticmethod
    def validate(language: Language, kind: Kind, data: KnowledgeInput) -> KnowledgeInput:
        scripts = {normalize(script): script for script in language.scripts}
        script = scripts.get(normalize(data.script))
        if script is None:
            raise InvalidContribution("Select a writing script configured for this language.")
        if kind != Kind.GRAMMAR and not data.meaning:
            raise InvalidContribution("Enter the meaning for this contribution.")
        if kind == Kind.GRAMMAR and (not data.category or not data.explanation):
            raise InvalidContribution("Enter a rule category and a simple explanation.")
        if kind != Kind.VOCABULARY and data.additional_meanings:
            raise InvalidContribution("Additional meanings are available for vocabulary entries.")
        meanings = [normalize(value) for value in [data.meaning, *data.additional_meanings] if value]
        if len(meanings) != len(set(meanings)):
            raise InvalidContribution("Enter distinct meanings.")
        if len({normalize(key) for key in data.attributes}) != len(data.attributes):
            raise InvalidContribution("Use each grammatical attribute only once.")

        variants = []
        identities = set()
        for variant in data.variants:
            variant_script = scripts.get(normalize(variant.script)) if variant.script else script
            if variant_script is None:
                raise InvalidContribution("Select a configured writing script for each alternative form.")
            if variant.kind == FormKind.TRANSLITERATION and variant_script == script:
                raise InvalidContribution("Choose a different writing script for a transliteration.")
            if variant.kind == FormKind.SPELLING and variant_script != script:
                raise InvalidContribution("An alternative spelling uses the same writing script.")
            identity = (variant.kind, variant_script, normalize(variant.text), normalize(variant.meaning))
            if identity in identities:
                raise InvalidContribution("Enter distinct alternative forms.")
            identities.add(identity)
            variants.append(variant.model_copy(update={"script": variant_script}))

        examples = []
        for example in data.examples:
            example_script = scripts.get(normalize(example.script)) if example.script else script
            if example_script is None:
                raise InvalidContribution("Select a configured writing script for each example.")
            examples.append(example.model_copy(update={"script": example_script}))
        return data.model_copy(update={"script": script, "variants": variants, "examples": examples})

    def _revision(self, entry, data, now, previous=None):
        fields = data.model_dump(exclude={
            "variants", "examples", "attributes", "additional_meanings", "source",
            "correction_reason", "expected_revision",
        })
        forms = [RevisionForm(kind="meaning", text=value) for value in data.additional_meanings]
        forms.extend(RevisionForm(**variant.model_dump()) for variant in data.variants)
        forms.extend(RevisionForm(kind="example", **example.model_dump()) for example in data.examples)
        searchable = [
            *fields.values(), *data.attributes.keys(), *data.attributes.values(),
            *(item for form in forms for item in (form.text, form.meaning)),
        ]
        return EntryRevision(
            **fields, id=str(uuid4()), entry_id=entry.id, status=Status.SELF_CONFIRMED,
            created_at=now, confirmed_at=now,
            number=previous.number + 1 if previous else 1,
            previous_revision_id=previous.id if previous else None,
            correction_reason=data.correction_reason if isinstance(data, Correction) else None,
            search_text="\n".join(normalize(value) for value in searchable if value),
            category_key=normalize(data.category) or None,
            contribution=Contribution(
                id=str(uuid4()), source_type=self.source_type, created_at=now, **data.source.model_dump(mode="json"),
            ),
            forms=forms,
            attributes=[GrammarAttribute(key=key, value=value) for key, value in data.attributes.items()],
        )
