"""Pack releases, compatibility checks and transactional review."""
import hashlib
from collections import defaultdict
from uuid import uuid4

from sqlalchemy import select

from linguaseed_pack import KINDS, PackError, load
from ..knowledge.repository import KnowledgeRepository
from ..knowledge.schemas import CONFIRMABLE_STATUSES, Confirmation, Kind, KnowledgeInput, SourceInput
from ..knowledge.service import KnowledgeService, PackSource, entry_read, fingerprint, normalize
from ..repositories import LanguageRepository
from ..schemas import LanguageCreate
from ..services import LanguageService, language_slug
from .archive import build, digest, encode, tables_for
from .models import Member, Release


class PackConflict(Exception):
    pass


def version_key(version):
    return tuple(map(int, version.split(".")))


def releases(session, language_id, direction, pack_id=None):
    query = select(Release).where(Release.language_id == language_id, Release.direction == direction)
    if pack_id:
        query = query.where(Release.pack_id == pack_id)
    return sorted(session.scalars(query), key=lambda row: version_key(row.version))


def members(session, language_id, pack_id):
    return list(session.scalars(select(Member).where(
        Member.language_id == language_id, Member.pack_id == pack_id
    )))


def export_preview(language, repository):
    entries = KnowledgeService(repository).eligible_for_ai(language.id)
    counts = {kind: sum(entry.kind == kind for entry in entries) for kind in KINDS}
    counts["alternative_forms"] = sum(len(entry.revision.variants) for entry in entries)
    previous = releases(repository.session, language.id, "export")
    return {"counts": counts, "latest_version": previous[-1].version if previous else None}


def export(language, repository, options):
    session = repository.session
    entries = KnowledgeService(repository).eligible_for_ai(language.id)
    if not entries:
        raise PackError("Confirm at least one lesson before exporting.")
    previous = releases(session, language.id, "export")
    pack_id = previous[-1].pack_id if previous else str(uuid4())
    links = {row.entry_id: row for row in members(session, language.id, pack_id)}
    for entry in entries:
        local = str(entry.id)
        if local not in links:
            links[local] = Member(language_id=language.id, pack_id=pack_id, entry_id=local,
                                  portable_id="e-" + uuid4().hex, revision=entry.revision.number)
            session.add(links[local])
        else:
            links[local].revision = entry.revision.number
    ids = {local: link.portable_id for local, link in links.items()}
    tables = tables_for(entries, ids, options.include_sources)
    metadata = {key: getattr(language, key) for key in ("name", "native_name", "code", "scripts")
                if getattr(language, key)}
    old = next((row for row in previous if row.version == options.version), None)
    if previous and version_key(options.version) < version_key(previous[-1].version):
        raise PackConflict("Choose a version at least as recent as the latest export.")
    binary, manifest = build(metadata, pack_id, options, tables, old.created_at if old else None)
    if old and old.digest != digest(manifest):
        raise PackConflict("This version already contains different content. Increase the pack version.")
    if not old:
        session.add(Release(language_id=language.id, pack_id=pack_id, version=options.version,
                            direction="export", digest=digest(manifest), created_at=manifest["created_at"],
                            trusted=True))
    return binary


def compatible(language, metadata):
    same_name = normalize(language.name) == normalize(metadata.name)
    same_code = language.code and metadata.code and normalize(language.code) == normalize(metadata.code)
    if language.code and metadata.code and not same_code:
        return False
    return bool((same_name or same_code) and
                {normalize(s) for s in metadata.scripts} <= {normalize(s) for s in language.scripts})


def unpack(pack, language):
    forms = defaultdict(list)
    for form in pack.alternative_forms:
        forms[form["entry_id"]].append({k: v for k, v in form.items() if k != "entry_id"})
    for kind in KINDS:
        for item in getattr(pack, kind):
            fields = dict(item)
            portable_id = fields.pop("id")
            author = fields.pop("author", None) or pack.manifest.get("author")
            attribution = fields.pop("attribution", None) or pack.manifest.get("attribution")
            origin = PackSource(pack.manifest["pack_id"], pack.manifest["version"], portable_id, author, attribution)
            source = SourceInput(source_name=attribution or author, licence=fields.pop("licence", pack.manifest["licence"]))
            data = KnowledgeInput(**fields, variants=forms[portable_id], source=source)
            yield origin, Kind(kind), KnowledgeService.validate(language, Kind(kind), data)


def signature(data):
    # The normal duplicate key omits examples and alternatives. Compare those too
    # before calling a match exact, so an enriched entry is never silently lost.
    fields = data.model_dump(mode="json", include=set(KnowledgeInput.model_fields) - {"source", "notes"})
    for key in ("variants", "examples", "additional_meanings"):
        fields[key].sort(key=encode)
    return encode(fields)


def slot(kind, item):
    return (kind, normalize(item.text), normalize(item.script), normalize(item.meaning_language),
            normalize(item.category), normalize(item.context),
            normalize(item.dialect), normalize(item.formality),
            tuple(sorted((normalize(k), normalize(v)) for k, v in item.attributes.items())))


def plan(session, binary, target_id):
    scope = session.info.get("review_scope")
    pack = load(binary, max_total=512 * 1024, max_entries=150) if scope else load(binary)
    m = pack.manifest
    metadata = LanguageCreate.model_validate(pack.language)
    registry = LanguageRepository(session)
    languages = registry.list()
    options = [item for item in languages if compatible(item, metadata)]
    target = next((item for item in options if item.id == target_id), None)
    can_create = not any(item.slug == language_slug(metadata.name) for item in languages)
    if not target_id and not can_create:
        target = next((item for item in options if item.slug == language_slug(metadata.name)), None)
    errors, warnings = [], []
    if not target and (target_id or not can_create):
        errors.append("Choose a compatible language with matching scripts and language identity.")
    if not sum(m["counts"][kind] for kind in KINDS):
        errors.append("The pack contains no lessons.")
    current, links, previous = [], {}, []
    if target:
        current = [entry_read(*row) for row in KnowledgeRepository(session).current(target.id)]
        links = {row.portable_id: row for row in members(session, target.id, m["pack_id"])}
        previous = releases(session, target.id, "import", m["pack_id"])
    old = next((row for row in previous if row.version == m["version"]), None)
    content_digest = digest(m)
    issued = session.scalars(select(Release).where(
        Release.pack_id == m["pack_id"], Release.version == m["version"]
    ))
    if any(row.digest != content_digest for row in issued):
        errors.append("This pack version already exists with different content.")
    if previous and version_key(m["version"]) < version_key(previous[-1].version):
        errors.append("A newer version of this pack is already installed.")
    if previous and not old and not errors:
        warnings.append("New version. Changes to existing lessons require manual review.")
    by_id = {str(e.id): e for e in current}
    by_key = {(e.kind, fingerprint(e.revision, e.kind)): e for e in current}
    slots = {slot(e.kind, e.revision) for e in current}
    rows, items, counts = [], [], {"new": 0, "duplicate": 0, "conflict": 0}
    seen = {}
    new_slots = set()
    for origin, kind, data in unpack(pack, target or metadata):
        portable = origin.portable_id
        identity = (kind, fingerprint(data, kind))
        linked = links.get(portable)
        match = by_id.get(linked.entry_id) if linked else by_key.get(identity)
        reason = None
        if match:
            exact = match.kind == kind and signature(match.revision) == signature(data)
            action = "duplicate" if exact else "conflict"
            if not exact:
                reason = "Existing lesson has different content."
        elif linked or slot(kind, data) in slots:
            action = "conflict"
            reason = "This form already has a different meaning or rule."
        elif identity in seen:
            action = "duplicate" if signature(data) == seen[identity] else "conflict"
            if action == "conflict":
                reason = "The pack has inconsistent versions of this lesson."
        elif slot(kind, data) in new_slots:
            action = "conflict"
            reason = "The pack contains another meaning for this form."
        else:
            action = "new"
            seen[identity] = signature(data)
            new_slots.add(slot(kind, data))
        counts[action] += 1
        rows.append((origin, kind, data, match, action))
        items.append({"id": portable, "kind": kind, "text": data.text, "meaning": data.meaning or data.explanation,
                      "action": action, "reason": reason, "author": origin.author, "content": data.model_dump(mode="json")})
    if counts["conflict"]:
        warnings.append("Conflicts will be skipped. Existing lessons will stay as they are.")
    if counts["duplicate"]:
        warnings.append("Matching lessons will be skipped.")
    if old:
        warnings.append("This version has already been imported.")
    preview = {
        "manifest": m, "target_id": target.id if target else None, "can_create": can_create,
        "compatible": [{"id": item.id, "name": item.name} for item in options],
        "counts": counts, "entries": items, "errors": errors, "warnings": warnings,
    }
    # Bind confirmation to the reviewed ZIP, destination and current revision set.
    snapshot = [(str(e.id), e.revision.number, e.revision.status) for e in current]
    review = encode([hashlib.sha256(binary).hexdigest(), preview, snapshot])
    preview["review"] = hashlib.sha256((scope or b"") + review).hexdigest()
    return preview, rows, target, metadata, old


def import_pack(session, binary, target_id, review, trust):
    preview, rows, target, metadata, old = plan(session, binary, target_id)
    if preview["review"] != review:
        raise PackConflict("The pack or destination changed. Review the import again.")
    if preview["errors"]:
        raise PackConflict(preview["errors"][0])
    if not target:
        target = LanguageService(LanguageRepository(session, commit_on_write=False)).register(metadata)
    manifest = preview["manifest"]
    pack_id, version = manifest["pack_id"], manifest["version"]
    repository = KnowledgeRepository(session, commit_on_write=False)
    service = KnowledgeService(repository)
    imported, confirmed = 0, 0
    for origin, kind, data, match, action in rows:
        portable = origin.portable_id
        if action == "new":
            match = service.create(target, kind, data, pack=origin, trusted=trust)
            imported += 1
        elif action == "conflict" or not match:
            continue
        elif (trust and match.revision.status in CONFIRMABLE_STATUSES
              and match.revision.source.source_type == "language_pack"
              and match.revision.source.import_batch_ref == pack_id
              and match.revision.source.dataset_version == version):
            current = repository.get(target.id, kind, str(match.id))
            service.confirm(*current, Confirmation(expected_revision=match.revision.number))
            confirmed += 1
        if not session.get(Member, (target.id, pack_id, portable)):
            session.add(Member(language_id=target.id, pack_id=pack_id, portable_id=portable,
                               entry_id=str(match.id), revision=match.revision.number))
    if not old:
        session.add(Release(language_id=target.id, pack_id=pack_id, version=version, direction="import",
                            digest=digest(manifest), created_at=manifest["created_at"], trusted=trust))
    elif trust:
        old.trusted = True
    return {"language_id": target.id, "name": target.name, "imported": imported, "confirmed": confirmed,
            "trusted": trust, "duplicates": preview["counts"]["duplicate"], "conflicts": preview["counts"]["conflict"]}
