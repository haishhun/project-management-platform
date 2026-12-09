from uuid import uuid4

import pytest

from app.core.exceptions import ResourceDoesNotExistException
from app.models.task import TaskPriority, TaskStatus
from app.repositories import TaskRepository, UserRepository
from app.services.project import ProjectService
from app.services.project_member import ProjectMemberService
from app.services.task import TaskService


def test_create_task_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )
    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )
    task = task_service.create(
        project_id=project.id,
        actor_id=member.id,
        title="New Task",
    )

    assert task.project_id == project.id
    assert task.title == "New Task"
    assert task.created_by_id == member.id
    assert task.assigned_to_id is None
    assert task.status == TaskStatus.TODO
    assert task.priority == TaskPriority.MEDIUM


def test_create_task_with_assignee(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    target = user_repo.create(
        email="target@example.com",
        password_hash="hashed_password1",
        first_name="Target",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )
    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=target.id,
    )

    task = task_service.create(
        project_id=project.id,
        actor_id=member.id,
        title="New Task",
        assigned_to_id=target.id,
    )

    assert task.assigned_to_id == target.id
    assert task.created_by_id == member.id
    assert task.project_id == project.id


def test_create_task_assignee_not_in_project(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)
    task_repo = TaskRepository(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    non_member = user_repo.create(
        email="non_member@example.com",
        password_hash="hashed_password1",
        first_name="Non-Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.create(
            project_id=project.id,
            actor_id=member.id,
            title="New Task",
            assigned_to_id=non_member.id,
        )

    tasks_list = task_repo.get_all_by_project(project_id=project.id)

    assert len(tasks_list) == 0


def test_create_task_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    task_service = TaskService(session)
    task_repo = TaskRepository(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    non_member = user_repo.create(
        email="non_member@example.com",
        password_hash="hashed_password1",
        first_name="Non-Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.create(
            project_id=project.id,
            actor_id=non_member.id,
            title="New Task",
        )

    tasks_list = task_repo.get_all_by_project(project_id=project.id)

    assert len(tasks_list) == 0


def test_create_task_project_not_found(session):
    user_repo = UserRepository(session)
    task_service = TaskService(session)

    user = user_repo.create(
        email="user@example.com",
        password_hash="hashed_password",
        first_name="User",
        last_name="User",
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.create(
            project_id=uuid4(),
            actor_id=user.id,
            title="New Task",
        )


def test_get_task_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )
    task = task_service.create(
        project_id=project.id, actor_id=owner.id, title="New Task"
    )
    result = task_service.get_by_id(task_id=task.id, actor_id=member.id)

    assert result.id == task.id
    assert result.title == "New Task"


def test_get_task_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    non_member = user_repo.create(
        email="non_member@example.com",
        password_hash="hashed_password1",
        first_name="Non-Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )
    task = task_service.create(
        project_id=project.id, actor_id=owner.id, title="New Task"
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.get_by_id(task_id=task.id, actor_id=non_member.id)


def test_get_task_not_found(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.get_by_id(task_id=uuid4(), actor_id=member.id)


def test_list_tasks_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )
    task1 = task_service.create(
        project_id=project.id, actor_id=owner.id, title="New Task"
    )
    task2 = task_service.create(
        project_id=project.id, actor_id=owner.id, title="New Task 2"
    )

    tasks = task_service.list_by_project(project_id=project.id, actor_id=member.id)

    assert len(tasks) == 2
    assert {t.id for t in tasks} == {task1.id, task2.id}


def test_list_tasks_empty(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_service = ProjectMemberService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    member = user_repo.create(
        email="member@example.com",
        password_hash="hashed_password1",
        first_name="Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )

    project_member_service.add_member(
        project_id=project.id,
        actor_id=owner.id,
        user_id=member.id,
    )

    tasks = task_service.list_by_project(project_id=project.id, actor_id=member.id)

    assert len(tasks) == 0


def test_list_tasks_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    task_service = TaskService(session)

    owner = user_repo.create(
        email="owner@example.com",
        password_hash="hashed_password",
        first_name="Owner",
        last_name="User",
    )
    non_member = user_repo.create(
        email="non_member@example.com",
        password_hash="hashed_password1",
        first_name="Non-Member",
        last_name="User",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Test Project",
    )
    with pytest.raises(ResourceDoesNotExistException):
        task_service.list_by_project(project_id=project.id, actor_id=non_member.id)


def test_list_tasks_project_not_found(session):
    user_repo = UserRepository(session)
    task_service = TaskService(session)

    user = user_repo.create(
        email="user@example.com",
        password_hash="hashed_password",
        first_name="User",
        last_name="User",
    )

    with pytest.raises(ResourceDoesNotExistException):
        task_service.list_by_project(project_id=uuid4(), actor_id=user.id)
