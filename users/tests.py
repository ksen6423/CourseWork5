import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_user_registration(api_client):
    url = reverse("users:register")
    payload = {
        "email": "newuser@example.com",
        "password": "StrongPassword123!",
    }
    response = api_client.post(url, data=payload)

    assert response.status_code == status.HTTP_201_CREATED
    assert User.objects.filter(email="newuser@example.com").exists()


@pytest.mark.django_db
def test_token_obtain(api_client):
    user = User.objects.create_user(
        email="test@example.com",
        password="StrongPassword123!",
    )
    url = reverse("users:token_obtain")
    response = api_client.post(
        url,
        data={"email": user.email, "password": "StrongPassword123!"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.data
    assert "refresh" in response.data
