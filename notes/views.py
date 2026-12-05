
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate
from django.contrib.auth import login
from django.contrib.auth import logout
from .models import Note
from django.db import connection
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.contrib.auth.decorators import login_required
import logging

from cryptography.fernet import Fernet
from django.conf import settings

# Create your views here.

logger = logging.getLogger(__name__)

def home(request):
    return render(request, "notes/home.html")




def register(request):
    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        # Flaw 3: The submitted password is accepted without checking its strength.
        # This lets users choose easy-to-guess passwords that make accounts easier to break into.

        # Correct version for flaw #3: validate the password against Django's configured rules.
        # If it fails validation, show an error instead of creating the account.
        # try:
        #     validate_password(password)
        # except ValidationError:
        #     return render(
        #         request,
        #         "notes/register.html",
        #         {"error": "Weak password"}
        #     )

        # User.objects.create_user(
        #     username=username,
        #     password=password
        # )

        return redirect("/")

    return render(request, "notes/register.html")

def login_view(request):
    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        # Flaw 4: Failed login attempts are not recorded in a security log.
        # Without those records, an administrator may not notice repeated password-guessing attempts.

        if user:
            login(request, user)

            return redirect("/notes/")

        # Correct version for flaw #4: write successful and failed login attempts to the logger.
        # These records help administrators investigate suspicious sign-in activity.
        # if user:
        #     login(request, user)

        #     logger.info(
        #         f"Successful login: {username}"
        #     )

        #     return redirect("/notes/")
        # else:

        #     logger.warning(
        #         f"Failed login attempt: {username}"
        #     )

    return render(request, "notes/login.html")


def logout_view(request):
    logout(request)

    return redirect("/")


@login_required
def create_note(request):

    if request.method == "POST":

        title = request.POST.get("title")
        content = request.POST.get("content")
        secret = request.POST.get("secret")

        # Flaw 5: The secret is saved as plain text instead of being encrypted.
        #Anyone who can read the database can read the secret directly.
        Note.objects.create(
            owner=request.user,
            title=title,
            content=content,
            secret=secret
        )

        # Correct version for flaw #5: encrypt the secret before it is written to the database.
        # The database then contains ciphertext, which requires the Fernet key to read.
        # There is still code to uncomment in note_view() to decrypt the secret when it is displayed to the user.
        # if not settings.FERNET_KEY:
        #     raise ImproperlyConfigured("Set the FERNET_KEY environment variable.")
        # cipher = Fernet(settings.FERNET_KEY.encode("ascii"))
        # encrypted_secret = (
        #     cipher.encrypt(secret.encode("utf-8")).decode("ascii")
        #     if secret else ""
        # )
        # Note.objects.create(
        #     owner=request.user,
        #     title=title,
        #     content=content,
        #     secret=encrypted_secret
        # )

        return redirect("/notes/")

    return render(request, "notes/create.html")

@login_required
def notes_view(request):

    notes = Note.objects.filter(
        owner=request.user
    )

    return render(
        request,
        "notes/notes.html",
        {"notes": notes}
    )

@login_required
def note_view(request, id):

    # No ownership check
    #1 Broken Access Control
    note = Note.objects.get(id=id)

    # Correct version for flaw #1: retrieve the note only if it belongs to the current user.
    # A note owned by someone else is not returned, so it cannot be viewed through this request.
    # Keep in mind that note_delete() also needs the same ownership check to prevent a user from deleting someone else's note.
    # note = Note.objects.get(
    #     id=id,
    #     owner=request.user,
    # )

    secret = note.secret or ""
    # Correct version for flaw #5: decrypt the stored ciphertext when displaying the note.
    # The key lets the application show the original secret to the authorized user.
    # if not settings.FERNET_KEY:
    #     raise ImproperlyConfigured("Set the FERNET_KEY environment variable.")
    # cipher = Fernet(settings.FERNET_KEY.encode("ascii"))
    # secret = (
    #     cipher.decrypt(note.secret.encode("ascii")).decode("utf-8")
    #     if note.secret else ""
    # )

    return render(
        request,
        "notes/note.html",
        {"note": note, "secret": secret}
    )

@login_required
def delete_note(request, id):

    # Flaw 1: This lookup checks the note ID but not who owns the note.
    # Any logged-in user who knows another note's ID can delete it.
    note = Note.objects.get(id=id)
    # Correct version for flaw #1: include the current user in the note lookup.
    # This prevents a user from deleting a note owned by someone else.
    # note = Note.objects.get(
    #     id=id,
    #     owner=request.user
    #     )

    note.delete()

    return redirect("/notes/")

@login_required
def search_view(request):

    results = []

    query = request.GET.get("q")

    if query:

        with connection.cursor() as cursor:
            cursor.execute(
                # Flaw 2: The search text is inserted directly into the SQL command.
                # Crafted input can change the query instead of being treated only as search text.
                f"SELECT * FROM notes_note WHERE title LIKE '%{query}%'"
                
            )

            results = cursor.fetchall()

            # Correct version for flaw #2: use a parameterized query or the ORM below.
            # User input is then treated as search data, not as part of the SQL command.
            # cursor.execute(
            #     "SELECT * FROM notes_note WHERE title LIKE %s",
            #     [f"%{query}%"]
            # )

            # results = Note.objects.filter(
            #     owner=request.user,
            #     title__icontains=query
            # )

            

    return render(
        request,
        "notes/search.html",
        {"results": results}
    )
