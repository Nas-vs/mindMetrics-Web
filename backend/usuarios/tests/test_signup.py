"""Tests del flujo de registro."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from .factories import UserFactory

User = get_user_model()


def signup_data(**overrides) -> dict:
    data = {
        "email": "newuser@mindmetrics.test",
        "username": "newuser",
        "password1": "S3guroPassw0rd!",
        "password2": "S3guroPassw0rd!",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestSignup:

    def test_signup_requires_consent(self, client):
        """Sin consentimiento aceptado, el registro redirige a aceptarlo."""
        resp = client.get(reverse("register"))
        assert resp.status_code == 302
        assert resp.url == reverse("consentimiento")

    def test_accepting_consent_redirects_to_signup(self, client):
        resp = client.post(reverse("consentimiento"))
        assert resp.status_code == 302
        assert resp.url == reverse("register")
        assert client.get(reverse("register")).status_code == 200

    def test_signup_get_renders_form(self, client_with_consent):
        resp = client_with_consent.get(reverse("register"))
        assert resp.status_code == 200
        assert b"<form" in resp.content

    def test_signup_success_creates_user_and_redirects_to_enroll(self, client_with_consent):
        resp = client_with_consent.post(reverse("register"), data=signup_data())
        assert resp.status_code == 302
        assert resp.url == reverse("enroll_2fa")
        user = User.objects.get(email="newuser@mindmetrics.test")
        # El registro crea también el par en la tabla de dominio `usuario`.
        assert user.usuario_dominio is not None
        assert user.usuario_dominio.email == user.email

    def test_signup_rejects_duplicate_email(self, client_with_consent):
        UserFactory(email="dup@mindmetrics.test")
        resp = client_with_consent.post(
            reverse("register"),
            data=signup_data(email="dup@mindmetrics.test", username="x"),
        )
        assert resp.status_code == 200
        assert b"Ya existe" in resp.content
        assert User.objects.filter(email="dup@mindmetrics.test").count() == 1

    def test_signup_rejects_weak_password(self, client_with_consent):
        resp = client_with_consent.post(
            reverse("register"),
            data=signup_data(
                email="weak@mindmetrics.test", username="weak",
                password1="12345", password2="12345",
            ),
        )
        assert resp.status_code == 200
        # Validator MinimumLength (10 chars) o CommonPassword se dispara.
        assert not User.objects.filter(email="weak@mindmetrics.test").exists()

    def test_signup_rejects_mismatched_passwords(self, client_with_consent):
        resp = client_with_consent.post(
            reverse("register"),
            data=signup_data(
                email="mm@mindmetrics.test", username="mm",
                password2="0troPassw0rd!",
            ),
        )
        assert resp.status_code == 200
        assert b"no coinciden" in resp.content
        assert not User.objects.filter(email="mm@mindmetrics.test").exists()
