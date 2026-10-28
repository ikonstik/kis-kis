import structlog
from typing import List, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.datetime_utils import utc_now
from app.core.exceptions import (
    AssignmentNotFoundError,
    AssignmentSkipNotAllowedError,
    ChatSessionNotFoundError,
    ChildNotFoundError,
    DatabaseError,
    ProcessingRestrictedError,
    UserNotFoundError,
)
from app.core.privacy import ensure_processing_allowed, journal_fragment
from app.core.transactions import TransactionMixin
from app.models.assignment import Assignment
from app.repositories.assignment_repo import AssignmentRepository, AssignmentTaskRepository
from app.repositories.chat_session_repo import ChatSessionRepository
from app.repositories.child_repo import ChildRepository
from app.repositories.message_repo import MessageRepository
from app.repositories.prefilter_hit_repo import PrefilterHitRepository
from app.repositories.user_repo import UserRepository
from app.schemas.assignment import (
    AssignmentListResponse,
    AssignmentProgressResponse,
    AssignmentResponse,
    AssignmentTaskResponse,
)
from app.services.llm.service import LLMService
from app.services.content_safety import scan_input, scan_output

logger = structlog.get_logger()


class AssignmentService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.session_repo = ChatSessionRepository(db)
        self.message_repo = MessageRepository(db)
        self.prefilter_hit_repo = PrefilterHitRepository(db)
        self.assignment_repo = AssignmentRepository(db)
        self.task_repo = AssignmentTaskRepository(db)

    def to_response(self, assignment: Assignment) -> AssignmentResponse:
        tasks = sorted(assignment.tasks, key=lambda t: t.position)
        return AssignmentResponse(
            id=assignment.id,
            child_id=assignment.child_id,
            source_session_id=assignment.source_session_id,
            chat_session_id=assignment.chat_session_id,
            title=assignment.title,
            parent_instructions=getattr(assignment, "parent_instructions", None),
            status=assignment.status,
            stars_awarded=assignment.stars_awarded,
            stars_possible=sum(task.stars for task in tasks),
            tasks_total=len(tasks),
            tasks_correct=sum(1 for task in tasks if task.status == "correct"),
            created_at=assignment.created_at,
            completed_at=assignment.completed_at,
            tasks=[
                AssignmentTaskResponse(
                    id=task.id,
                    position=task.position,
                    prompt=task.prompt,
                    status=task.status,
                    attempts=getattr(task, "attempts", 0),
                    can_skip=(
                        task.status == "pending" and getattr(task, "attempts", 0) >= 3
                    ),
                    child_answer=task.child_answer,
                    feedback=task.feedback,
                    stars=task.stars,
                    answered_at=task.answered_at,
                )
                for task in tasks
            ],
        )

    async def _verify_parent_child(self, parent_id: UUID, child_id: UUID):
        parent = await self.user_repo.get_by_id(parent_id)
        if not parent:
            raise UserNotFoundError(f"User with id {parent_id} not found")
        child = await self.child_repo.get_by_id(child_id)
        if not child or child.parent_id != parent.id:
            raise ChildNotFoundError("Child not found for this parent")
        ensure_processing_allowed(parent)
        return child

    async def _ensure_child_processing_allowed(self, child) -> None:
        parent_id = getattr(child, "parent_id", None)
        if parent_id is None:
            return
        parent = await self.user_repo.get_by_id(parent_id)
        if not parent:
            raise UserNotFoundError(f"User with id {parent_id} not found")
        ensure_processing_allowed(parent)

    async def _record_safety_event(
        self,
        child,
        user_message: str,
        category: str,
        source: str = "input",
        action: str = "logged",
    ) -> None:
        if getattr(child, "journal_consent", False) is not True:
            return
        await self.prefilter_hit_repo.delete_expired()
        await self.prefilter_hit_repo.create(
            {
                "child_id": child.id,
                "parent_id": child.parent_id,
                "user_message": journal_fragment(user_message),
                "matched_category": category,
                "source": source,
                "action": action,
            }
        )
        logger.warning(
            "Assignment safety event",
            child_id=str(child.id),
            category=category,
            source=source,
            action=action,
        )

    async def _get_source_chat(self, child_id: UUID, source_session_id: UUID):
        source = await self.session_repo.get_by_id(source_session_id)
        if not source or source.child_id != child_id or source.kind != "chat":
            raise ChatSessionNotFoundError("Source chat session not found")
        return source

    async def suggest_from_session(
        self,
        parent_id: UUID,
        child_id: UUID,
        source_session_id: UUID,
        llm_service: LLMService,
        rejected: list[dict] | None = None,
        accepted: list[dict] | None = None,
    ) -> dict:
        child = await self._verify_parent_child(parent_id, child_id)
        source = await self._get_source_chat(child_id, source_session_id)
        history = await self.message_repo.get_page(source.id, limit=20)
        excerpt = "\n".join(
            f"{msg.role}: {(msg.content or '')[:400]}" for msg in history
        )
        title, tasks = await llm_service.generate_assignment_candidates(
            child_name=child.name,
            grade=child.grade,
            chat_title=source.title,
            parent_summary=source.parent_summary,
            conversation_excerpt=excerpt or source.title,
            rejected=rejected,
            accepted=accepted,
        )
        return {
            "title": title[:200],
            "candidates": [
                {"prompt": item["prompt"], "answer": item["answer"]} for item in tasks
            ],
        }

    async def create_from_session(
        self,
        parent_id: UUID,
        child_id: UUID,
        source_session_id: UUID,
        tasks: list[dict],
        title: str | None = None,
    ) -> AssignmentResponse:
        try:
            if len(tasks) != 3:
                raise DatabaseError("Нужно ровно 3 задания")
            child = await self._verify_parent_child(parent_id, child_id)
            source = await self._get_source_chat(child_id, source_session_id)
            assignment_title = (title or f"Задания: {source.title}").strip()[:200]

            active_assignment = await self.session_repo.get_active_by_child_id(
                child_id, kind="assignment"
            )
            if active_assignment:
                await self.session_repo.update(
                    active_assignment.id, {"is_active": False}
                )

            assignment_session = await self.session_repo.create(
                {
                    "child_id": child_id,
                    "title": assignment_title,
                    "kind": "assignment",
                    "is_active": True,
                }
            )
            assignment = await self.assignment_repo.create(
                {
                    "child_id": child_id,
                    "source_session_id": source.id,
                    "chat_session_id": assignment_session.id,
                    "title": assignment_title,
                    "parent_instructions": None,
                    "status": "open",
                    "stars_awarded": 0,
                }
            )
            for index, task in enumerate(tasks, start=1):
                prompt = (task.get("prompt") or "").strip()
                answer = (task.get("answer") or "").strip()
                await self.task_repo.create(
                    {
                        "assignment_id": assignment.id,
                        "position": index,
                        "prompt": prompt,
                        "check_rubric": answer,
                        "status": "pending",
                        "attempts": 0,
                        "stars": 1,
                    }
                )

            first = tasks[0]
            intro = (
                f"Привет, {child.name}! Родитель подготовил задания по теме "
                f"«{source.title}». За каждое верное решение ты получишь звезду.\n\n"
                f"Задание 1 из {len(tasks)}:\n{first['prompt']}\n\n"
                "Напиши ответ или ход решения своими словами."
            )
            await self.message_repo.create(
                {
                    "chat_session_id": assignment_session.id,
                    "role": "assistant",
                    "content": intro,
                    "model_used": "gigachat",
                    "tokens_used": 0,
                }
            )
            await self._commit()
            created = await self.assignment_repo.get_with_tasks(assignment.id)
            if not created:
                raise DatabaseError("Assignment was created but could not be loaded")
            return self.to_response(created)
        except (
            UserNotFoundError,
            ChildNotFoundError,
            ChatSessionNotFoundError,
            ProcessingRestrictedError,
        ):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error("Failed to create assignment", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to create assignment: {e}") from e

    async def list_for_child(
        self, parent_id: UUID, child_id: UUID
    ) -> AssignmentListResponse:
        child = await self._verify_parent_child(parent_id, child_id)
        assignments = await self.assignment_repo.list_by_child_id(child_id)
        return AssignmentListResponse(
            assignments=[self.to_response(item) for item in assignments],
            total=len(assignments),
            stars_earned=child.stars_earned,
        )

    def _task_response(self, task) -> AssignmentTaskResponse:
        attempts = getattr(task, "attempts", 0)
        return AssignmentTaskResponse(
            id=task.id,
            position=task.position,
            prompt=task.prompt,
            status=task.status,
            attempts=attempts,
            can_skip=task.status == "pending" and attempts >= 3,
            child_answer=task.child_answer,
            feedback=task.feedback,
            stars=task.stars,
            answered_at=task.answered_at,
        )

    def _progress_response(self, assignment: Assignment) -> AssignmentProgressResponse:
        tasks = sorted(assignment.tasks, key=lambda task: task.position)
        current = next((task for task in tasks if task.status == "pending"), None)
        return AssignmentProgressResponse(
            assignment_id=assignment.id,
            session_id=assignment.chat_session_id,
            status=assignment.status,
            current_task=self._task_response(current) if current else None,
            attempts=getattr(current, "attempts", 0) if current else 0,
            can_skip=(
                current.status == "pending"
                and getattr(current, "attempts", 0) >= 3
                if current
                else False
            ),
            task_position=current.position if current else None,
            tasks_total=len(tasks),
            tasks_correct=sum(task.status == "correct" for task in tasks),
            tasks_skipped=sum(task.status == "skipped" for task in tasks),
            stars_awarded=assignment.stars_awarded,
        )

    async def get_progress(
        self, child_id: UUID, session_id: UUID
    ) -> AssignmentProgressResponse:
        assignment = await self.assignment_repo.get_by_chat_session_id(session_id)
        if not assignment or assignment.child_id != child_id:
            raise AssignmentNotFoundError("Assignment not found for this chat")
        return self._progress_response(assignment)

    async def submit_answer(
        self,
        child_id: UUID,
        session_id: UUID,
        user_message: str,
        llm_service: LLMService,
    ) -> Tuple[str, UUID, dict]:
        try:
            return await self._submit_answer_transaction(
                child_id=child_id,
                session_id=session_id,
                user_message=user_message,
                llm_service=llm_service,
            )
        except (AssignmentNotFoundError, ChildNotFoundError, ProcessingRestrictedError):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to submit assignment answer",
                error=str(e),
                child_id=str(child_id),
                session_id=str(session_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to submit assignment answer: {e}") from e

    async def skip_current_task(
        self,
        child_id: UUID,
        session_id: UUID,
        llm_service: LLMService,
    ) -> Tuple[str, AssignmentProgressResponse, dict]:
        try:
            assignment = (
                await self.assignment_repo.get_by_chat_session_id_for_update(session_id)
            )
            if not assignment or assignment.child_id != child_id:
                raise AssignmentNotFoundError("Assignment not found for this chat")

            child = await self.child_repo.get_by_id(child_id)
            if not child:
                raise ChildNotFoundError(f"Child with id {child_id} not found")
            await self._ensure_child_processing_allowed(child)

            tasks = sorted(assignment.tasks, key=lambda task: task.position)
            current = next(
                (task for task in tasks if task.status == "pending"),
                None,
            )
            if assignment.status == "completed" or current is None:
                raise AssignmentSkipNotAllowedError("No task is available to skip")
            if getattr(current, "attempts", 0) < 3:
                raise AssignmentSkipNotAllowedError(
                    "Task can only be skipped after 3 incorrect attempts"
                )

            explanation = await llm_service.explain_assignment_task(
                child_name=child.name,
                grade=child.grade,
                task_prompt=current.prompt,
                check_rubric=current.check_rubric,
            )
            output_decision = scan_output(explanation)
            if output_decision:
                await self._record_safety_event(
                    child,
                    "Пропустить задание",
                    output_decision.category,
                    source="output",
                )
            current.status = "skipped"
            current.feedback = explanation
            current.answered_at = utc_now()

            remaining = [task for task in tasks if task.status == "pending"]
            parts = [f"Задание пропущено. {explanation}"]
            if remaining:
                nxt = remaining[0]
                parts.append(
                    f"\nЗадание {nxt.position} из {len(tasks)}:\n{nxt.prompt}\n\n"
                    "Напиши ответ или ход решения своими словами."
                )
            else:
                assignment.status = "completed"
                assignment.completed_at = utc_now()
                parts.append(
                    f"\nВсе задания завершены! Всего звёзд: {child.stars_earned} ★"
                )

            reply = "\n".join(parts)
            await self.message_repo.create(
                {
                    "chat_session_id": session_id,
                    "role": "user",
                    "content": "Пропустить задание",
                    "model_used": "gigachat",
                    "tokens_used": 0,
                }
            )
            await self.message_repo.create(
                {
                    "chat_session_id": session_id,
                    "role": "assistant",
                    "content": reply,
                    "model_used": "gigachat",
                    "tokens_used": 0,
                }
            )
            await self.session_repo.update(session_id, {"updated_at": utc_now()})
            await self._commit()
            progress = self._progress_response(assignment)
            return reply, progress, {
                "stars_earned": child.stars_earned,
                "title": assignment.title,
                "attempts": (
                    progress.current_task.attempts if progress.current_task else None
                ),
                "can_skip": (
                    progress.current_task.can_skip if progress.current_task else False
                ),
                "task_position": progress.task_position,
                "tasks_total": progress.tasks_total,
            }
        except (
            AssignmentNotFoundError,
            AssignmentSkipNotAllowedError,
            ChildNotFoundError,
            ProcessingRestrictedError,
        ):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to skip assignment task",
                error=str(e),
                child_id=str(child_id),
                session_id=str(session_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to skip assignment task: {e}") from e

    async def _submit_answer_transaction(
        self,
        child_id: UUID,
        session_id: UUID,
        user_message: str,
        llm_service: LLMService,
    ) -> Tuple[str, UUID, dict]:
        assignment = await self.assignment_repo.get_by_chat_session_id_for_update(
            session_id
        )
        if not assignment or assignment.child_id != child_id:
            raise AssignmentNotFoundError("Assignment not found for this chat")

        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        await self._ensure_child_processing_allowed(child)
        safety_decision = scan_input(
            user_message,
            getattr(child, "safety_level", "standard"),
        )
        if safety_decision:
            await self._record_safety_event(
                child,
                user_message,
                safety_decision.category,
            )
        stars_total = child.stars_earned

        pending = next(
            (task for task in sorted(assignment.tasks, key=lambda t: t.position)
             if task.status == "pending"),
            None,
        )
        if assignment.status == "completed" or pending is None:
            reply = (
                "Все задания уже выполнены. Попроси родителя составить новые "
                f"или загляни в обычный чат. У тебя {child.stars_earned} ★"
            )
            await self.message_repo.create(
                {
                    "chat_session_id": session_id,
                    "role": "user",
                    "content": user_message,
                    "model_used": "gigachat",
                    "tokens_used": 0,
                }
            )
            await self.message_repo.create(
                {
                    "chat_session_id": session_id,
                    "role": "assistant",
                    "content": reply,
                    "model_used": "gigachat",
                    "tokens_used": 0,
                }
            )
            await self.session_repo.update(session_id, {"updated_at": utc_now()})
            await self._commit()
            return reply, session_id, {
                "stars_earned": child.stars_earned,
                "title": assignment.title,
                "attempts": None,
                "can_skip": False,
                "task_position": None,
                "tasks_total": len(assignment.tasks),
            }

        await self.message_repo.create(
            {
                "chat_session_id": session_id,
                "role": "user",
                "content": user_message,
                "model_used": "gigachat",
                "tokens_used": 0,
            }
        )

        check = await llm_service.check_assignment_answer(
            child_name=child.name,
            grade=child.grade,
            task_prompt=pending.prompt,
            check_rubric=pending.check_rubric,
            child_answer=user_message,
        )
        output_decision = scan_output(str(check.get("feedback") or ""))
        if output_decision:
            await self._record_safety_event(
                child,
                user_message,
                output_decision.category,
                source="output",
            )
        parts: List[str] = []
        if check["correct"]:
            pending.status = "correct"
            pending.child_answer = user_message
            pending.feedback = check["feedback"]
            pending.answered_at = utc_now()
            assignment.stars_awarded += pending.stars
            stars_total = await self.child_repo.increment_stars(
                child_id, pending.stars
            )
            parts.append(f"Верно! {check['feedback']}\n+{pending.stars} ★")

            remaining = [
                task
                for task in sorted(assignment.tasks, key=lambda t: t.position)
                if task.status == "pending"
            ]
            if remaining:
                nxt = remaining[0]
                total = len(assignment.tasks)
                parts.append(
                    f"\nЗадание {nxt.position} из {total}:\n{nxt.prompt}\n\n"
                    "Напиши ответ или ход решения своими словами."
                )
            else:
                assignment.status = "completed"
                assignment.completed_at = utc_now()
                parts.append(
                    f"\nВсе задания выполнены! Всего звёзд: {stars_total} ★"
                )
        else:
            pending.attempts = getattr(pending, "attempts", 0) + 1
            pending.child_answer = user_message
            pending.feedback = check["feedback"]
            parts.append(
                f"Пока не совсем так. {check['feedback']}\n"
                "Попробуй ответить ещё раз."
            )

        reply = "\n".join(parts)
        await self.message_repo.create(
            {
                "chat_session_id": session_id,
                "role": "assistant",
                "content": reply,
                "model_used": "gigachat",
                "tokens_used": 0,
            }
        )
        await self.session_repo.update(session_id, {"updated_at": utc_now()})
        await self._commit()
        current = next(
            (
                task
                for task in sorted(assignment.tasks, key=lambda item: item.position)
                if task.status == "pending"
            ),
            None,
        )
        return reply, session_id, {
            "stars_earned": stars_total,
            "title": assignment.title,
            "attempts": getattr(current, "attempts", 0) if current else None,
            "can_skip": (
                getattr(current, "attempts", 0) >= 3 if current else False
            ),
            "task_position": current.position if current else None,
            "tasks_total": len(assignment.tasks),
        }
