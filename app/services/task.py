from collections.abc import Sequence
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ResourceDoesNotExistException,
)
from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories import (
    ProjectMemberRepository,
    ProjectRepository,
    TaskRepository,
)
from app.repositories.task import UNSET, _Unset


class TaskService:
    def __init__(self, db: Session):
        self.db = db
        self.project_repo = ProjectRepository(db)
        self.project_member_repo = ProjectMemberRepository(db)
        self.task_repo = TaskRepository(db)

    def create(
        self,
        project_id: UUID,
        actor_id: UUID,
        title: str,
        description: str | None = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        status: TaskStatus = TaskStatus.TODO,
        assigned_to_id: UUID | None = None,
        due_date: date | None = None,
    ) -> Task:
        try:
            project = self.project_repo.get_by_id(project_id=project_id)
            if project is None:
                raise ResourceDoesNotExistException("Project does not exist.")
            project_membership = self.project_member_repo.get_by_project_and_member(
                project_id=project_id, user_id=actor_id
            )
            if project_membership is None:
                raise ResourceDoesNotExistException("Project does not exist.")
            if assigned_to_id is not None:
                assignee_membership = (
                    self.project_member_repo.get_by_project_and_member(
                        project_id=project_id, user_id=assigned_to_id
                    )
                )
                if assignee_membership is None:
                    raise ResourceDoesNotExistException(
                        "User is not associated with this project."
                    )
            new_task = self.task_repo.create(
                project_id=project_id,
                title=title,
                description=description,
                priority=priority,
                status=status,
                assigned_to_id=assigned_to_id,
                due_date=due_date,
                created_by_id=actor_id,
            )
            self.db.commit()
            return new_task
        except Exception:
            self.db.rollback()
            raise

    def get_by_id(self, task_id: UUID, actor_id: UUID) -> Task:
        task = self.task_repo.get_by_id(task_id=task_id)
        if task is None:
            raise ResourceDoesNotExistException("Task does not exist.")

        actor_membership = self.project_member_repo.get_by_project_and_member(
            project_id=task.project_id, user_id=actor_id
        )
        if actor_membership is None:
            raise ResourceDoesNotExistException("Task does not exist.")

        return task

    def list_by_project(self, project_id: UUID, actor_id: UUID) -> Sequence[Task]:
        project = self.project_repo.get_by_id(project_id=project_id)
        if project is None:
            raise ResourceDoesNotExistException("Project does not exist.")
        project_membership = self.project_member_repo.get_by_project_and_member(
            project_id=project_id, user_id=actor_id
        )
        if project_membership is None:
            raise ResourceDoesNotExistException("Project does not exist.")

        tasks = self.task_repo.get_all_by_project(project_id=project_id)

        return tasks

    def update(
        self,
        task_id: UUID,
        actor_id: UUID,
        *,
        title: str | None = None,
        description: str | None | _Unset = UNSET,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        assigned_to_id: UUID | None | _Unset = UNSET,
        due_date: date | None | _Unset = UNSET,
    ) -> Task:
        try:
            task = self.task_repo.get_by_id(task_id=task_id)
            if task is None:
                raise ResourceDoesNotExistException("Task does not exist.")
            actor_membership = self.project_member_repo.get_by_project_and_member(
                project_id=task.project_id, user_id=actor_id
            )
            if actor_membership is None:
                raise ResourceDoesNotExistException("Task does not exist.")
            if not isinstance(assigned_to_id, _Unset) and assigned_to_id is not None:
                assignee_membership = (
                    self.project_member_repo.get_by_project_and_member(
                        project_id=task.project_id, user_id=assigned_to_id
                    )
                )
                if assignee_membership is None:
                    raise ResourceDoesNotExistException(
                        "User is not associated with this project."
                    )
            updated_task = self.task_repo.update(
                task_id=task_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                assigned_to_id=assigned_to_id,
                due_date=due_date,
            )
            self.db.commit()
            return updated_task
        except Exception:
            self.db.rollback()
            raise
