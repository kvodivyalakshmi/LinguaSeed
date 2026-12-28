from sqlalchemy import and_, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import EntryRevision, KnowledgeEntry
from .schemas import CONFIRMABLE_STATUSES, READY_STATUSES, Kind, KnowledgeStats, Status


class KnowledgeConflict(Exception):
    pass


def current_join():
    return and_(
        EntryRevision.entry_id == KnowledgeEntry.id,
        EntryRevision.number == KnowledgeEntry.current_revision,
    )


class KnowledgeRepository:
    def __init__(self, session: Session, *, commit_on_write: bool = True):
        self.commit_on_write = commit_on_write
        self.session = session

    def get(self, language_id: str, kind: Kind, entry_id: str):
        query = self._scope(language_id, kind).where(KnowledgeEntry.id == entry_id)
        return self.session.execute(query).one_or_none()

    def _scope(self, language_id: str, kind: Kind | None = None):
        query = select(KnowledgeEntry, EntryRevision).join(EntryRevision, current_join()).where(
            KnowledgeEntry.language_id == language_id,
        )
        if kind is not None:
            query = query.where(KnowledgeEntry.kind == kind)
        return query

    def current(self, language_id: str):
        return self.session.execute(self._scope(language_id)).all()

    def eligible_for_ai(self, language_id: str, kind: Kind | None = None):
        """Select only current revisions with recorded human confirmation."""
        return self.session.execute(
            self._scope(language_id, kind).where(EntryRevision.status.in_(READY_STATUSES))
            .order_by(KnowledgeEntry.kind, KnowledgeEntry.id)
        ).all()

    def browse(self, language_id, kind, page, page_size, search, script, status, category_key):
        query = self._scope(language_id, kind)
        if search:
            query = query.where(EntryRevision.search_text.contains(search, autoescape=True))
        if script is not None:
            query = query.where(EntryRevision.script == script)
        if status == "ready":
            query = query.where(EntryRevision.status.in_(READY_STATUSES))
        elif status == "needs_confirmation":
            query = query.where(EntryRevision.status.in_(CONFIRMABLE_STATUSES))
        elif status:
            query = query.where(EntryRevision.status == status)
        if category_key:
            query = query.where(EntryRevision.category_key == category_key)
        total = self.session.scalar(select(func.count()).select_from(query.subquery()))
        rows = self.session.execute(
            query.order_by(KnowledgeEntry.updated_at.desc(), KnowledgeEntry.id)
            .offset((page - 1) * page_size).limit(page_size)
        ).all()
        return rows, total

    def history(self, entry_id: str):
        return self.session.scalars(
            select(EntryRevision).where(EntryRevision.entry_id == entry_id)
            .order_by(EntryRevision.number.desc())
        ).all()

    def add(self, entry: KnowledgeEntry, revision: EntryRevision):
        self.session.add(entry)
        try:
            self.session.flush()
            self.session.add(revision)
            if self.commit_on_write:
                self.session.commit()
            else:
                self.session.flush()
        except IntegrityError as error:
            self._handle_integrity_error(error)

    def correct(self, entry: KnowledgeEntry, previous: EntryRevision, revision: EntryRevision, fingerprint: str):
        try:
            result = self.session.execute(
                update(KnowledgeEntry).where(
                    KnowledgeEntry.id == entry.id,
                    KnowledgeEntry.current_revision == previous.number,
                ).values(
                    current_revision=revision.number,
                    fingerprint=fingerprint,
                    updated_at=revision.created_at,
                )
            )
            if result.rowcount != 1:
                self.session.rollback()
                raise KnowledgeConflict("This entry has changed. Reload it before saving a correction.")
            self.session.refresh(previous)
            previous.superseded_from_status = previous.status
            previous.status = Status.SUPERSEDED
            self.session.add(revision)
            if self.commit_on_write:
                self.session.commit()
            else:
                self.session.flush()
        except IntegrityError as error:
            self._handle_integrity_error(error)

    def confirm(self, entry: KnowledgeEntry, revision: EntryRevision, timestamp: str):
        # Acquire the same entry write lock as correction and check the active
        # revision, so a stale confirmation cannot activate superseded content.
        entry_result = self.session.execute(
            update(KnowledgeEntry).where(
                KnowledgeEntry.id == entry.id,
                KnowledgeEntry.current_revision == revision.number,
            ).values(updated_at=timestamp)
        )
        if entry_result.rowcount != 1:
            self.session.rollback()
            raise KnowledgeConflict("This entry has changed. Reload it before confirming.")
        result = self.session.execute(
            update(EntryRevision).where(
                EntryRevision.id == revision.id,
                EntryRevision.status.in_(CONFIRMABLE_STATUSES),
            ).values(status=Status.SELF_CONFIRMED, confirmed_at=timestamp)
        )
        if result.rowcount != 1:
            self.session.rollback()
            raise KnowledgeConflict("This entry no longer needs confirmation. Reload it to see its status.")
        if self.commit_on_write:
            self.session.commit()
        else:
            self.session.flush()

    def _handle_integrity_error(self, error: IntegrityError):
        self.session.rollback()
        if "UNIQUE constraint failed: knowledge_entries.language_id, knowledge_entries.kind, knowledge_entries.fingerprint" in str(error.orig):
            raise KnowledgeConflict("A matching contribution already exists. Open it to add a correction.") from error
        raise error

    def stats(self, language_ids: list[str]) -> dict[str, KnowledgeStats]:
        totals = {language_id: KnowledgeStats() for language_id in language_ids}
        if not language_ids:
            return totals
        query = (
            select(KnowledgeEntry.language_id, KnowledgeEntry.kind, EntryRevision.status, func.count())
            .join(EntryRevision, current_join())
            .where(KnowledgeEntry.language_id.in_(language_ids))
            .group_by(KnowledgeEntry.language_id, KnowledgeEntry.kind, EntryRevision.status)
        )
        fields = {Kind.VOCABULARY: "vocabulary_count", Kind.SENTENCES: "sentence_count", Kind.GRAMMAR: "grammar_rule_count"}
        for language_id, kind, status, count in self.session.execute(query):
            stats = totals[language_id]
            field = fields[kind]
            setattr(stats, field, getattr(stats, field) + count)
            if status in READY_STATUSES:
                stats.ready_count += count
            elif status in CONFIRMABLE_STATUSES:
                stats.needs_confirmation_count += count
            if status == Status.PENDING:
                stats.pending_count += count
            elif status == Status.APPROVED:
                stats.approved_count += count
        return totals
