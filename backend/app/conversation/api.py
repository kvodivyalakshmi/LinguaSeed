import logging
from datetime import UTC, datetime
from functools import partial
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field
from sqlalchemy import select, update

from ..knowledge.api import Workspace
from ..knowledge.repository import KnowledgeConflict, KnowledgeRepository
from ..knowledge.schemas import Correction, InputModel, KnowledgeInput, Text
from ..knowledge.service import InvalidContribution, KnowledgeService
from .models import Conversation
from .provider import ProviderError
from .feedback import Action as FeedbackAction
from .service import Message, State, apply_feedback, ask, same_lesson, teach

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/languages/{language_id}/conversations", tags=["Conversational teaching"])


class Action(InputModel):
    version: int = Field(ge=0)


class CardAction(Action):
    draft_id: UUID | None = None


class Turn(Action):
    text: Text
    groq_consent: bool = Field(default=False, strict=True)


class FeedbackInput(Action):
    prediction_id: UUID
    action: FeedbackAction
    text: Text | None = None


class Save(CardAction):
    content: KnowledgeInput


class Review(InputModel):
    draft_id: UUID
    content: KnowledgeInput


class SaveAll(Action):
    reviews: list[Review] | None = None


def timestamp():
    return datetime.now(UTC).isoformat()


def read(row: Conversation):
    return {"id": row.id, "version": row.version, **State.model_validate(row.state).public()}


def load(workspace: Workspace, conversation_id: UUID, action: Action | None = None):
    language, repository = workspace
    row = repository.session.scalar(select(Conversation).where(
        Conversation.id == str(conversation_id), Conversation.language_id == language.id,
    ))
    if not row:
        raise HTTPException(404, "Conversation not found.")
    if action and row.version != action.version:
        raise HTTPException(409, "This conversation changed. Reload it before continuing.")
    return row


def write(workspace: Workspace, row: Conversation, state: State):
    session = workspace[1].session
    version = row.version + 1
    payload = state.model_dump(mode="json")
    changed = session.execute(update(Conversation).where(
        Conversation.id == row.id, Conversation.version == row.version,
    ).values(version=version, updated_at=timestamp(), state=payload))
    if changed.rowcount != 1:
        session.rollback()
        raise HTTPException(409, "This conversation changed. Reload it before continuing.")
    result = {"id": row.id, "version": version, **state.public()}
    session.commit()
    return result


@router.get("")
def history(workspace: Workspace):
    language, repository = workspace
    rows = repository.session.scalars(select(Conversation).where(
        Conversation.language_id == language.id,
    ).order_by(Conversation.updated_at.desc()))
    return [
        {"id": row.id, "title": row.state["messages"][0]["text"][:70] if row.state["messages"] else "New conversation"}
        for row in rows
    ]


@router.post("", status_code=201)
def start(workspace: Workspace):
    language, repository = workspace
    row = Conversation(id=str(uuid4()), language_id=language.id, version=0,
                       updated_at=timestamp(), state=State().model_dump(mode="json"))
    repository.session.add(row)
    repository.session.commit()
    return read(row)


@router.get("/{conversation_id}")
def get(workspace: Workspace, conversation_id: UUID):
    return read(load(workspace, conversation_id))


@router.post("/{conversation_id}/messages")
def message(workspace: Workspace, conversation_id: UUID, data: Turn, request: Request):
    language, repository = workspace
    row = load(workspace, conversation_id, data)
    state = State.model_validate(row.state)
    entries = KnowledgeService(repository).eligible_for_ai(language.id)
    # Release the read transaction before waiting for the network.
    repository.session.expunge(row)
    repository.session.expunge(language)
    repository.session.commit()
    try:
        provider = request.app.state.provider
        if request.app.state.hosted:
            visitor = request.state.visitor
            if row.version >= 50:
                raise ProviderError(409, "Start a new conversation to continue.")
            provider = SimpleNamespace(extract=partial(provider.extract, visitor=visitor, consent=data.groq_consent))
        teach(language, state, data.text, entries, provider)
    except ProviderError as error:
        logger.warning("conversation provider status=%d", error.status)
        headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
        raise HTTPException(error.status, str(error), headers=headers) from None
    except Exception as error:
        logger.error("conversation processing failure type=%s", type(error).__name__)
        raise HTTPException(500, "Could not process this turn. Your previous conversation is available.") from None
    if not request.app.state.hosted:
        logger.info("conversation intent=%s origin=%s", state.intent, state.origin)
    return write(workspace, row, state)


@router.post("/{conversation_id}/feedback")
def feedback(workspace: Workspace, conversation_id: UUID, data: FeedbackInput):
    language, repository = workspace
    row = load(workspace, conversation_id, data)
    state = State.model_validate(row.state)
    prediction = next((p for p in state.predictions if p.id == data.prediction_id), None)
    if not prediction:
        raise HTTPException(404, "Prediction not found.")
    if data.text:
        state.messages.append(Message(role="user", text=data.text))
    apply_feedback(state, prediction, data.action, data.text, KnowledgeService(repository).eligible_for_ai(language.id))
    return write(workspace, row, state)


def select_draft(state: State, draft_id: UUID | None):
    if not draft_id and len(state.drafts) == 1:
        return state.drafts[0]
    draft = next((item for item in state.drafts if item.id == draft_id), None)
    if not draft:
        raise HTTPException(409, "Choose an active review card before continuing.")
    return draft


@router.post("/{conversation_id}/cancel")
def cancel(workspace: Workspace, conversation_id: UUID, data: CardAction):
    row = load(workspace, conversation_id, data)
    state = State.model_validate(row.state)
    state.drafts.remove(select_draft(state, data.draft_id))
    state.intent = "cancellation"
    state.origin = "rules"
    ask(state, "Draft discarded." + (f" {len(state.drafts)} still ready for review." if state.drafts else ""))
    return write(workspace, row, state)


def save(workspace: Workspace, row: Conversation, state: State, reviews: list[Review]):
    language, repository = workspace
    service = KnowledgeService(KnowledgeRepository(repository.session, commit_on_write=False),
                               source_type="conversation")
    saved = []
    duplicates = 0
    entries = service.eligible_for_ai(language.id)
    try:
        for review in reviews:
            draft = select_draft(state, review.draft_id)
            content = service.validate(language, draft.kind, review.content)
            saved_entry = None
            if draft.entry_id:
                previous = repository.get(language.id, draft.kind, str(draft.entry_id))
                if not previous:
                    raise KnowledgeConflict("The original entry is unavailable.")
                correction = Correction(**content.model_dump(), expected_revision=draft.expected_revision)
                saved_entry = service.correct(language, draft.kind, *previous, correction)
            elif any(same_lesson(e, draft.kind, content) for e in entries):
                duplicates += 1
            else:
                saved_entry = service.create(language, draft.kind, content)
            if saved_entry:
                saved.append(saved_entry)
                entries = [e for e in entries if e.id != saved_entry.id] + [saved_entry]
                for prediction in state.predictions:
                    for event in prediction.feedback:
                        if event.draft_id == draft.id:
                            event.saved_entry = saved_entry.id
                            event.saved_revision = saved_entry.revision.number
                            event.saved_text = saved_entry.revision.text
            state.drafts.remove(draft)
    except InvalidContribution as error:
        repository.session.rollback()
        raise HTTPException(422, str(error)) from None
    except KnowledgeConflict as error:
        repository.session.rollback()
        raise HTTPException(409, str(error)) from None
    state.intent = "confirmation"
    state.origin = "rules"
    if len(saved) == 1 and not duplicates and not state.pending and len(reviews) == 1:
        ask(state, f"Saved to your knowledge base. Revision {saved[0].revision.number} is ready to use.")
    else:
        ask(state, f"{len(saved)} saved, {duplicates} already existed, {len(state.pending)} need clarification.")
    return write(workspace, row, state)


@router.post("/{conversation_id}/confirm")
def confirm(workspace: Workspace, conversation_id: UUID, data: Save):
    row = load(workspace, conversation_id, data)
    state = State.model_validate(row.state)
    draft = select_draft(state, data.draft_id)
    return save(workspace, row, state, [Review(draft_id=draft.id, content=data.content)])


@router.post("/{conversation_id}/confirm-all")
def confirm_all(workspace: Workspace, conversation_id: UUID, data: SaveAll):
    row = load(workspace, conversation_id, data)
    state = State.model_validate(row.state)
    reviews = data.reviews if data.reviews is not None else [
        Review(draft_id=d.id, content=d.content) for d in state.drafts
    ]
    if not reviews or len(reviews) != len(state.drafts) or {r.draft_id for r in reviews} != {d.id for d in state.drafts}:
        raise HTTPException(409, "Review the current cards before confirming all.")
    return save(workspace, row, state, reviews)
