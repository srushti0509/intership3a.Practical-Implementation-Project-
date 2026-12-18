
import pytest
import app as app_module


@pytest.fixture
def client(tmp_path):
    app_module.DATABASE = str(tmp_path / "test_database.db")
    app_module.app.config["TESTING"] = True
    app_module.init_db()

    with app_module.app.test_client() as client:
        yield client


def register_student(client):
    return client.post("/register", data={
        "name": "Test Student",
        "email": "student@example.com",
        "password": "password123"
    }, follow_redirects=True)


def login_student(client):
    return client.post("/login", data={
        "email": "student@example.com",
        "password": "password123"
    }, follow_redirects=True)


def test_home_requires_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.location

def test_student_registration(client):
    response = register_student(client)
    assert response.status_code == 200
    assert b"Registration successful" in response.data


def test_student_login(client):
    register_student(client)
    response = login_student(client)
    assert response.status_code == 200
    assert b"Student Task Management Dashboard" in response.data


def test_invalid_login(client):
    response = client.post("/login", data={
        "email": "wrong@example.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_add_task(client):
    register_student(client)
    login_student(client)

    response = client.post("/add", data={
        "title": "Complete Internship Project",
        "description": "Finish the practical implementation",
        "priority": "High",
        "deadline": ""
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Complete Internship Project" in response.data


def test_empty_task_title(client):
    register_student(client)
    login_student(client)

    response = client.post("/add", data={
        "title": "",
        "description": "",
        "priority": "Medium",
        "deadline": ""
    }, follow_redirects=True)

    assert b"Task title is required" in response.data
