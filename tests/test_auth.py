"""Tests for authentication endpoints."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
class TestRegister:
    def test_register_success(self, api_client):
        response = api_client.post('/api/v1/auth/register/', {
            'username': 'newuser',
            'email': 'new@test.com',
            'password': 'NewUser@1234',
            'full_name': 'New User',
            'role': 'STAFF',
        })
        assert response.status_code == 201
        data = response.json()
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['email'] == 'new@test.com'

    def test_register_weak_password(self, api_client):
        response = api_client.post('/api/v1/auth/register/', {
            'username': 'weakpw',
            'email': 'weak@test.com',
            'password': 'password',
            'full_name': 'Weak Pass',
            'role': 'STAFF',
        })
        assert response.status_code == 400

    def test_register_duplicate_email(self, api_client, admin_user):
        response = api_client.post('/api/v1/auth/register/', {
            'username': 'anotherguy',
            'email': 'admin@test.com',
            'password': 'Admin@1234',
            'full_name': 'Another Guy',
            'role': 'STAFF',
        })
        assert response.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_success(self, api_client, admin_user):
        response = api_client.post('/api/v1/auth/login/', {
            'email': 'admin@test.com',
            'password': 'Admin@1234',
        })
        assert response.status_code == 200
        data = response.json()
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['role'] == 'ADMIN'

    def test_login_wrong_password(self, api_client, admin_user):
        response = api_client.post('/api/v1/auth/login/', {
            'email': 'admin@test.com',
            'password': 'WrongPassword@1',
        })
        assert response.status_code == 401

    def test_login_nonexistent_user(self, api_client):
        response = api_client.post('/api/v1/auth/login/', {
            'email': 'nobody@test.com',
            'password': 'Admin@1234',
        })
        assert response.status_code == 401


@pytest.mark.django_db
class TestChangePassword:
    def test_change_password_success(self, admin_client, admin_user):
        response = admin_client.post('/api/v1/auth/change-password/', {
            'old_password': 'Admin@1234',
            'new_password': 'NewAdmin@5678',
        })
        assert response.status_code == 200

    def test_change_password_wrong_old(self, admin_client):
        response = admin_client.post('/api/v1/auth/change-password/', {
            'old_password': 'Wrong@1234',
            'new_password': 'NewAdmin@5678',
        })
        assert response.status_code == 422
