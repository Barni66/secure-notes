from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import migrations


def encrypt_existing_secrets(apps, schema_editor):
    Note = apps.get_model("notes", "Note")
    database = schema_editor.connection.alias

    notes = (
        Note.objects.using(database)
        .exclude(secret__isnull=True)
        .exclude(secret="")
        .iterator()
    )
    keys = list(
        dict.fromkeys(
            key
            for key in (settings.LEGACY_FERNET_KEY, settings.FERNET_KEY)
            if key
        )
    )
    ciphers = [Fernet(key.encode("ascii")) for key in keys]

    for note in notes:
        is_encrypted = False
        for cipher in ciphers:
            try:
                cipher.decrypt(note.secret.encode("ascii"))
            except (InvalidToken, UnicodeEncodeError):
                continue
            is_encrypted = True
            break

        if not is_encrypted:
            if not ciphers:
                raise RuntimeError(
                    "Set FERNET_KEY before migrating existing note secrets."
                )
            encrypted = ciphers[0].encrypt(note.secret.encode("utf-8"))
            note.secret = encrypted.decode("ascii")
            note.save(using=database, update_fields=["secret"])


class Migration(migrations.Migration):
    dependencies = [
        ("notes", "0002_note_secret"),
    ]

    operations = [
        migrations.RunPython(encrypt_existing_secrets),
    ]
