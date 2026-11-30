from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.exceptions import ForbiddenException, ResourceDoesNotExistException
from app.models import Project
from app.models.project_member import ProjectRole
from app.repositories import (
    ProjectMemberRepository,
    ProjectRepository,
    TaskRepository,
    UserRepository,
)
from app.services.project import ProjectService


def test_create_project_and_assign_owner(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    membership = ProjectMemberRepository(session).get_by_project_and_member(
        project.id,
        user.id,
    )
    assert project.id is not None
    assert membership is not None
    assert project.name == "Backend Platform"
    assert project.description == "A project management platform"
    assert membership.user_id == user.id
    assert membership.role == ProjectRole.OWNER


def test_create_project_owner_not_found(session):
    project_service = ProjectService(session)

    with pytest.raises(ResourceDoesNotExistException):
        project_service.create(
            owner_id=uuid4(),
            name="Project with invalid user",
        )

    project = session.scalar(
        select(Project).where(Project.name == "Project with invalid user")
    )

    assert project is None


def test_create_project_rolls_back_when_membership_creation_fails(session, monkeypatch):
    user = UserRepository(session).create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    session.commit()

    project_service = ProjectService(session)

    def failing_create(*args, **kwargs):
        raise RuntimeError("membership insert failed")

    monkeypatch.setattr(project_service.project_member_repo, "create", failing_create)

    with pytest.raises(RuntimeError):
        project_service.create(owner_id=user.id, name="Rollback Project")

    project = session.scalar(select(Project).where(Project.name == "Rollback Project"))

    assert project is None
    assert UserRepository(session).get_by_id(user.id) is not None


def test_get_project_by_id_as_owner(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    retrieved_project = project_service.get_by_id(
        project_id=project.id, user_id=user.id
    )

    assert retrieved_project.id == project.id
    assert retrieved_project.name == project.name
    assert retrieved_project.description == project.description


def test_get_project_by_id_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_repo = ProjectMemberRepository(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    project_member_repo.create(
        project_id=project.id, user_id=member.id, role=ProjectRole.MEMBER
    )
    retrieved_project = project_service.get_by_id(
        project_id=project.id, user_id=member.id
    )

    assert retrieved_project.id == project.id
    assert retrieved_project.name == project.name
    assert retrieved_project.description == project.description


def test_get_project_by_id_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    non_member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    with pytest.raises(ResourceDoesNotExistException):
        project_service.get_by_id(project_id=project.id, user_id=non_member.id)


def test_get_project_by_id_not_found(session):
    project_service = ProjectService(session)

    with pytest.raises(ResourceDoesNotExistException):
        project_service.get_by_id(project_id=uuid4(), user_id=uuid4())


def test_list_by_user_returns_only_memberships(session):
    project_service = ProjectService(session)
    user_repo = UserRepository(session)
    project_member_repo = ProjectMemberRepository(session)
    user1 = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    user2 = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )

    project1 = project_service.create(
        owner_id=user1.id,
        name="Backend Platform",
        description="A project management platform",
    )

    project2 = project_service.create(
        owner_id=user2.id,
        name="2 Backend Platform",
        description="A project management platform",
    )
    project3 = project_service.create(
        owner_id=user2.id,
        name="3 Backend Platform",
        description="A project management platform",
    )

    project_member_repo.create(
        project_id=project2.id,
        user_id=user1.id,
        role=ProjectRole.MEMBER,
    )
    projects = project_service.list_by_user(user_id=user1.id)

    assert len(projects) == 2
    assert {project.id for project in projects} == {
        project1.id,
        project2.id,
    }
    assert project3.id not in {project.id for project in projects}


def test_list_by_user_returns_empty_list(session):
    project_service = ProjectService(session)
    user_repo = UserRepository(session)
    user1 = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    user2 = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )

    project_service.create(
        owner_id=user2.id,
        name="Backend Platform",
        description="A project management platform",
    )

    project_service.create(
        owner_id=user2.id,
        name="2 Backend Platform",
        description="A project management platform",
    )

    projects = project_service.list_by_user(user_id=user1.id)

    assert projects == []


def test_update_project_as_owner(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    updated_project = project_service.update(
        project_id=project.id,
        user_id=user.id,
        name="Project Management Platform",
        description="Updated description",
    )

    session.refresh(project)

    assert updated_project.id == project.id
    assert project.name == "Project Management Platform"
    assert project.description == "Updated description"


def test_update_project_name_only(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    updated_project = project_service.update(
        project_id=project.id,
        user_id=user.id,
        name="Project Management Platform",
    )

    session.refresh(project)

    assert updated_project.id == project.id
    assert project.name == "Project Management Platform"
    assert project.description == "A project management platform"


def test_update_project_description_only(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    updated_project = project_service.update(
        project_id=project.id, user_id=user.id, description="Updated description"
    )

    session.refresh(project)

    assert updated_project.id == project.id
    assert project.name == "Backend Platform"
    assert project.description == "Updated description"


def test_update_project_clears_description(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    user = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=user.id,
        name="Backend Platform",
        description="A project management platform",
    )
    updated_project = project_service.update(
        project_id=project.id,
        user_id=user.id,
        description=None,
    )

    session.refresh(project)

    assert updated_project.description is None
    assert project.description is None
    assert project.name == "Backend Platform"


def test_update_project_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_repo = ProjectMemberRepository(session)
    owner = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Backend Platform",
        description="A project management platform",
    )
    project_member_repo.create(
        project_id=project.id,
        user_id=member.id,
        role=ProjectRole.MEMBER,
    )
    with pytest.raises(ForbiddenException):
        project_service.update(
            project_id=project.id, user_id=member.id, name="New Name"
        )
    session.refresh(project)

    assert project.name == "Backend Platform"
    assert project.description == "A project management platform"


def test_update_project_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    owner = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    non_member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Backend Platform",
        description="A project management platform",
    )
    with pytest.raises(ResourceDoesNotExistException):
        project_service.update(
            project_id=project.id, user_id=non_member.id, name="New Name"
        )

    session.refresh(project)

    assert project.name == "Backend Platform"
    assert project.description == "A project management platform"


def test_update_project_not_found(session):
    project_service = ProjectService(session)
    with pytest.raises(ResourceDoesNotExistException):
        project_service.update(project_id=uuid4(), user_id=uuid4())


def test_delete_project_as_owner(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_repo = ProjectMemberRepository(session)
    task_repo = TaskRepository(session)
    owner = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Backend Platform",
        description="A project management platform",
    )
    task = task_repo.create(
        project_id=project.id,
        title="New Task",
        created_by_id=owner.id,
        assigned_to_id=owner.id,
    )

    project_id = project.id
    owner_id = owner.id
    task_id = task.id

    project_service.delete(project_id=project_id, user_id=owner_id)
    project_member = project_member_repo.get_by_project_and_member(
        project_id=project_id, user_id=owner_id
    )
    user = user_repo.get_by_id(user_id=owner_id)
    deleted_task = task_repo.get_by_id(task_id=task_id)

    assert user is not None
    assert project_member is None
    assert deleted_task is None
    with pytest.raises(ResourceDoesNotExistException):
        project_service.get_by_id(project_id=project_id, user_id=owner_id)


def test_delete_project_as_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_member_repo = ProjectMemberRepository(session)
    project_repo = ProjectRepository(session)
    owner = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Backend Platform",
        description="A project management platform",
    )
    project_member_repo.create(
        project_id=project.id,
        user_id=member.id,
        role=ProjectRole.MEMBER,
    )
    session.commit()
    with pytest.raises(ForbiddenException):
        project_service.delete(project_id=project.id, user_id=member.id)
    found_project = project_repo.get_by_id(project.id)
    found_project_membership = project_member_repo.get_by_project_and_member(
        project.id, member.id
    )

    assert found_project is not None
    assert found_project_membership is not None


def test_delete_project_as_non_member(session):
    user_repo = UserRepository(session)
    project_service = ProjectService(session)
    project_repo = ProjectRepository(session)
    owner = user_repo.create(
        email="a@test.com",
        password_hash="test_password_hash",
        first_name="Test1",
        last_name="Test2",
    )
    non_member = user_repo.create(
        email="a2@test.com",
        password_hash="test_password_hash2",
        first_name="Test3",
        last_name="Test4",
    )
    project = project_service.create(
        owner_id=owner.id,
        name="Backend Platform",
        description="A project management platform",
    )
    with pytest.raises(ResourceDoesNotExistException):
        project_service.delete(project_id=project.id, user_id=non_member.id)
    found_project = project_repo.get_by_id(project.id)

    assert found_project is not None


def test_delete_project_not_found(session):
    project_service = ProjectService(session)
    with pytest.raises(ResourceDoesNotExistException):
        project_service.delete(project_id=uuid4(), user_id=uuid4())
