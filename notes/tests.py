from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Note


class NoteSecretTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="note-owner",
            password="test-password",
        )
        self.client.force_login(self.user)

    def test_secret_is_saved_and_displayed_in_vulnerable_version(self):
        secret = "test-only secret"
        response = self.client.post(
            reverse("create"),
            {
                "title": "Demo note",
                "content": "Test content",
                "secret": secret,
            },
        )

        self.assertEqual(response.status_code, 302)
        note = Note.objects.get(owner=self.user, title="Demo note")
        self.assertEqual(note.secret, secret)

        response = self.client.get(reverse("note", args=[note.pk]))
        self.assertContains(response, secret)
