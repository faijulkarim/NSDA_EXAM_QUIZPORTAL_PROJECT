import random
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from Quiz_app.forms import *
from Quiz_app.models import *


staff_required = user_passes_test(lambda user: user.is_staff, login_url="login")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(form.cleaned_data["username"], form.cleaned_data["email"], form.cleaned_data["password"])
        login(request, user)
        messages.success(request, "Account created. Please complete your participant profile.")
        return redirect("profile")
    return render(request, "quiz/register.html", {"form": form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    error = None
    if request.method == "POST":
        identifier = request.POST.get("identifier", "").strip()
        password = request.POST.get("password", "")
        username = User.objects.filter(email__iexact=identifier).values_list("username", flat=True).first() or identifier
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("dashboard")
        error = "Invalid username/email or password."
    return render(request, "quiz/login.html", {"error": error})


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def profile_view(request):
    participant, _ = Participant.objects.get_or_create(user=request.user, defaults={"name": request.user.get_full_name() or request.user.username, "student_class": "", "age": 1, "gender": "Other", "institution": ""})
    form = ParticipantForm(request.POST or None, instance=participant)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Participant information saved.")
        return redirect("dashboard")
    return render(request, "quiz/profile.html", {"form": form})


@login_required
def dashboard(request):
    if not hasattr(request.user, "participant"):
        return redirect("profile")
    quizzes = Quiz.objects.filter(is_active=True).annotate(question_count=Count("questions"))
    attempted_ids = set(request.user.participant.attempts.values_list("quiz_id", flat=True))
    return render(request, "quiz/dashboard.html", {"quizzes": quizzes, "attempted_ids": attempted_ids})


@login_required
def take_quiz(request, quiz_id):
    if not hasattr(request.user, "participant"):
        return redirect("profile")
    quiz = get_object_or_404(Quiz, pk=quiz_id, is_active=True)
    if Questions_Attempt.objects.filter(participant=request.user.participant, quiz=quiz).exists():
        messages.info(request, "You have already submitted this quiz.")
        return redirect("result", quiz_id=quiz.id)
    questions = list(quiz.questions.prefetch_related("options"))
    random.shuffle(questions)
    for question in questions:
        question.shuffled_options = list(question.options.all())
        random.shuffle(question.shuffled_options)
    return render(request, "quiz/take_quiz.html", {"quiz": quiz, "questions": questions})


@login_required
@transaction.atomic
def submit_quiz(request, quiz_id):
    if request.method != "POST":
        return redirect("take_quiz", quiz_id=quiz_id)
    participant = get_object_or_404(Participant, user=request.user)
    quiz = get_object_or_404(Quiz, pk=quiz_id, is_active=True)
    if Questions_Attempt.objects.filter(participant=participant, quiz=quiz).exists():
        return redirect("result", quiz_id=quiz.id)
    questions = quiz.questions.prefetch_related("options")
    score = sum(1 for question in questions if question.options.filter(pk=request.POST.get(f"question_{question.id}"), is_correct=True).exists())
    Questions_Attempt.objects.create(participant=participant, quiz=quiz, score=score, total_questions=questions.count())
    return redirect("result", quiz_id=quiz.id)


@login_required
def result(request, quiz_id):
    quiz = get_object_or_404(Quiz, pk=quiz_id)

    attempt = get_object_or_404(
        Questions_Attempt,
        participant__user=request.user,
        quiz=quiz
    )

    rank = (
        Questions_Attempt.objects
        .filter(quiz=quiz, score__gt=attempt.score)
        .count()
        + 1
    )

    leaderboard = (
        Questions_Attempt.objects
        .filter(quiz=quiz)
        .select_related("participant")
        .order_by("-score")[:10]
    )

    return render(
        request,
        "quiz/result.html",
        {
            "quiz": quiz,
            "Questions_Attempt": attempt,
            "rank": rank,
            "leaderboard": leaderboard,
        }
    )

@staff_required
def manage_quizzes(request):
    quizzes = Quiz.objects.annotate(question_count=Count("questions")).order_by("-created_at")
    return render(request, "quiz/manage_quizzes.html", {"quizzes": quizzes})


@staff_required
def manage_quiz_form(request, quiz_id=None):
    quiz = get_object_or_404(Quiz, pk=quiz_id) if quiz_id else None
    form = QuizForm(request.POST or None, instance=quiz)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Quiz saved successfully.")
        return redirect("manage_quizzes")
    return render(request, "quiz/manage_quiz_form.html", {"form": form, "quiz": quiz})


@staff_required
def manage_questions(request, quiz_id):
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    form = QuestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        question = form.save(commit=False)
        question.quiz = quiz
        question.save()
        messages.success(request, "Question added. Now add its options.")
        return redirect("manage_options", question_id=question.id)
    questions = quiz.questions.prefetch_related("options")
    return render(request, "quiz/manage_questions.html", {"quiz": quiz, "form": form, "questions": questions})


# @staff_required
# def manage_options(request, question_id):
#     question = get_object_or_404(Question.objects.select_related("quiz"), pk=question_id)
#     form = OptionForm(request.POST or None)
#     if request.method == "POST" and form.is_valid():
#         option = form.save(commit=False)
#         option.question = question
#         option.save()
#         messages.success(request, "Option added successfully.")
#         return redirect("manage_options", question_id=question.id)
#     return render(request, "quiz/manage_options.html", {"question": question, "form": form, "options": question.options.all()})

@staff_required
def manage_options(request, question_id):
    question = get_object_or_404(
        Question.objects.select_related("quiz"),
        pk=question_id
    )

    options = question.options.all()

    if options.count() >= 2:
        messages.info(
            request,
            "This question already has 2 options."
        )

        return render(
            request,
            "quiz/manage_options.html",
            {
                "question": question,
                "form": None,
                "options": options
            }
        )

    form = OptionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        option = form.save(commit=False)
        option.question = question
        option.save()

        messages.success(
            request,
            "Option added successfully."
        )

        return redirect(
            "manage_options",
            question_id=question.id
        )

    return render(
        request,
        "quiz/manage_options.html",
        {
            "question": question,
            "form": form,
            "options": options
        }
    )
    
@staff_required
def delete_option(request, option_id):
    option = get_object_or_404(Option, pk=option_id)

    question_id = option.question.id

    option.delete()

    messages.success(
        request,
        "Option deleted successfully."
    )

    return redirect(
        "manage_options",
        question_id=question_id
    )

@staff_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    quiz_id = question.quiz.id
    question.delete()
    messages.success(request, "Question deleted successfully.")
    return redirect("manage_questions", quiz_id=quiz_id)

@staff_required
def delete_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    quiz.delete()
    messages.success(request, "Quiz deleted successfully.")
    return redirect("manage_quizzes")