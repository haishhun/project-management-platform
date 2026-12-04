from app.models.task import TaskPriority, TaskStatus
from app.repositories import UserRepository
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
