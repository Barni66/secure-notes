from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import migrations


def rotate_existing_secrets(apps, schema_editor):
    Note = apps.get_model("notes", "Note")
    database = schema_editor.connection.alias
    notes = (
        Note.objects.using(database)
        .exclude(secret__isnull=True)
        .exclude(secret="")
        .iterator()
    )

    old_cipher = None
    new_cipher = None
    for note in notes:
        if old_cipher is None:
            if not settings.LEGACY_FERNET_KEY or not settings.FERNET_KEY:
                raise RuntimeError(
                    "Set LEGACY_FERNET_KEY and FERNET_KEY to rotate existing secrets."
                )
            old_cipher = Fernet(settings.LEGACY_FERNET_KEY.encode("ascii"))
            new_cipher = Fernet(settings.FERNET_KEY.encode("ascii"))

        try:
            plaintext = old_cipher.decrypt(note.secret.encode("ascii"))
        except (InvalidToken, UnicodeEncodeError):
            try:
                plaintext = new_cipher.decrypt(note.secret.encode("ascii"))
            except (InvalidToken, UnicodeEncodeError):
                plaintext = note.secret.encode("utf-8")
            else:
                continue

        note.secret = new_cipher.encrypt(plaintext).decode("ascii")
        note.save(using=database, update_fields=["secret"])


class Migration(migrations.Migration):
    dependencies = [
        ("notes", "0003_encrypt_existing_secrets"),
    ]

    operations = [
        migrations.RunPython(rotate_existing_secrets),
    ]
