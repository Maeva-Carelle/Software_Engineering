import pytest

import app.api.v1.endpoints.user.crud as user_crud
from app.api.v1.endpoints.user.schemas import UserCreateSchema
from app.database.connection import SessionLocal


@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_user_create_read_delete(db):
    # Arrange
    new_user_name = 'test_user'
    number_of_users_before = len(user_crud.get_all_users(db))

    user = UserCreateSchema(username=new_user_name)

    # Act - Create
    db_user = user_crud.create_user(user, db)
    created_user_id = db_user.id

    # Assert - created
    users = user_crud.get_all_users(db)
    assert len(users) == number_of_users_before + 1

    # Act - Read
    read_user = user_crud.get_user_by_id(created_user_id, db)

    # Assert - correct user
    assert read_user.id == created_user_id
    assert read_user.username == new_user_name

    # Act - Delete
    user_crud.delete_user_by_id(created_user_id, db)

    # Assert - deleted
    users = user_crud.get_all_users(db)
    assert len(users) == number_of_users_before

    deleted_user = user_crud.get_user_by_id(created_user_id, db)
    assert deleted_user is None