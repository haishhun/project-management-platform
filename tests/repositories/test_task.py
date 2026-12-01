from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from app.core.exceptions import ResourceDoesNotExistException
from app.models.task import TaskPriority, TaskStatus
from app.repositories import ProjectRepository, TaskRepository, UserRepository


def test_create_task(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Test Task 1",
        created_by_id=user.id,
        description="Test Description 1",
        assigned_to_id=user.id,
        due_date=date(2027, 11, 1),
    )
    assert task.id is not None
    assert task.project_id == project.id
    assert task.title == "Test Task 1"
    assert task.created_by_id == user.id
    assert task.status == TaskStatus.TODO
    assert task.priority == TaskPriority.MEDIUM
    assert task.description == "Test Description 1"
    assert task.assigned_to_id == user.id
    assert task.due_date == date(2027, 11, 1)


def test_create_task_with_defaults(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Test Task 1",
        created_by_id=user.id,
    )
    assert task.id is not None
    assert task.status == TaskStatus.TODO
    assert task.priority == TaskPriority.MEDIUM
    assert task.description is None
    assert task.assigned_to_id is None
    assert task.due_date is None


def test_get_by_id(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Test Task 1",
        created_by_id=user.id,
    )
    search_result = task_repo.get_by_id(task_id=task.id)

    assert search_result is not None
    assert search_result.id == task.id
    assert search_result.project_id == project.id
    assert search_result.title == task.title
    assert search_result.created_by_id == user.id


def test_get_by_id_not_found(session):
    task_repo = TaskRepository(session)

    search_result = task_repo.get_by_id(uuid4())
    assert search_result is None


def test_all_by_project(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task1 = task_repo.create(
        project_id=project.id,
        title="Test Task 1",
        created_by_id=user.id,
    )
    task2 = task_repo.create(
        project_id=project.id,
        title="Test Task 2",
        created_by_id=user.id,
    )
    task1.created_at = datetime(2028, 11, 1, tzinfo=UTC)
    task2.created_at = datetime(2027, 11, 1, tzinfo=UTC)

    session.flush()

    all_tasks = task_repo.get_all_by_project(project_id=project.id)

    assert len(all_tasks) == 2
    assert all_tasks[0].title == "Test Task 2"
    assert all_tasks[1].title == "Test Task 1"
    assert all_tasks[0].created_at < all_tasks[1].created_at


def test_all_by_project_empty(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    all_tasks = task_repo.get_all_by_project(project_id=project.id)

    assert all_tasks == []


def test_update_task(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Original Task",
        description="Original Description",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user.id,
    )
    task_repo.update(
        task_id=task.id,
        title="Updated Title",
        status=TaskStatus.IN_PROGRESS,
        priority=TaskPriority.CRITICAL,
    )
    updated_task = task_repo.get_by_id(task.id)

    assert updated_task is not None
    assert updated_task.id == task.id
    assert updated_task.title == "Updated Title"
    assert updated_task.description == "Original Description"
    assert updated_task.status == TaskStatus.IN_PROGRESS
    assert updated_task.priority == TaskPriority.CRITICAL
    assert updated_task.assigned_to_id is None
    assert updated_task.due_date is None


def test_update_task_partial(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Original Task",
        description="Original Description",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user.id,
    )

    task_repo.update(task_id=task.id, title="Updated Title")
    updated_task = task_repo.get_by_id(task.id)

    assert updated_task is not None
    assert updated_task.id == task.id
    assert updated_task.title == "Updated Title"
    assert updated_task.description == "Original Description"
    assert updated_task.status == TaskStatus.TODO
    assert updated_task.priority == TaskPriority.LOW
    assert updated_task.assigned_to_id is None
    assert updated_task.due_date is None


def test_update_task_clears_nullable_fields(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)

    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )

    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )

    task = task_repo.create(
        project_id=project.id,
        title="Test Task 1",
        created_by_id=user.id,
        description="Original Description",
        assigned_to_id=user.id,
        due_date=date(2027, 11, 1),
    )

    task_repo.update(
        task_id=task.id,
        description=None,
        assigned_to_id=None,
        due_date=None,
    )

    updated_task = task_repo.get_by_id(task.id)

    assert updated_task is not None
    assert updated_task.description is None
    assert updated_task.assigned_to_id is None
    assert updated_task.due_date is None


def test_update_task_not_found(session):
    task_repo = TaskRepository(session)

    with pytest.raises(ResourceDoesNotExistException):
        task_repo.update(task_id=uuid4())


def test_delete_task(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    project = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    task = task_repo.create(
        project_id=project.id,
        title="Original Task",
        description="Original Description",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user.id,
    )

    task_repo.delete(task_id=task.id)

    assert task_repo.get_by_id(task.id) is None


def test_delete_task_not_found(session):
    task_repo = TaskRepository(session)

    with pytest.raises(ResourceDoesNotExistException):
        task_repo.delete(task_id=uuid4())


def test_unassign_user_in_project(session):
    task_repo = TaskRepository(session)
    project_repo = ProjectRepository(session)
    user_repo = UserRepository(session)
    user_1 = user_repo.create(
        first_name="Test",
        last_name="User",
        email="test@test.com",
        password_hash="original_hash",
    )
    user_2 = user_repo.create(
        first_name="Other",
        last_name="User",
        email="other@test.com",
        password_hash="original_hash2",
    )
    project_1 = project_repo.create(
        name="Test Project 1",
        description="Test Description 1",
    )
    project_2 = project_repo.create(
        name="Test Project 2",
        description="Test Description 2",
    )
    task_1 = task_repo.create(
        project_id=project_1.id,
        title="Original Task 1",
        description="Original Description 1",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user_1.id,
        assigned_to_id=user_1.id,
    )
    task_2 = task_repo.create(
        project_id=project_2.id,
        title="Original Task 2",
        description="Original Description 2",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user_1.id,
        assigned_to_id=user_1.id,
    )
    task_3 = task_repo.create(
        project_id=project_1.id,
        title="Original Task 3",
        description="Original Description 3",
        status=TaskStatus.TODO,
        priority=TaskPriority.LOW,
        created_by_id=user_1.id,
        assigned_to_id=user_2.id,
    )

    task_repo.unassign_user_in_project(project_id=project_1.id, user_id=user_1.id)
    session.refresh(task_1)
    session.refresh(task_2)
    session.refresh(task_3)

    assert task_1.assigned_to_id is None
    assert task_2.assigned_to_id == user_1.id
    assert task_3.assigned_to_id == user_2.id
