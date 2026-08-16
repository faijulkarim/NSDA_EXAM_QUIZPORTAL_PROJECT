from django.urls import path
from Quiz_app.views import *

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("register/", register_view, name="register"),
    path("login/", login_view, name="login"),
    path("accounts/login/", login_view, name="accounts_login"),
    path("logout/", logout_view, name="logout"),
    path("profile/", profile_view, name="profile"),
    path("quiz/<int:quiz_id>/", take_quiz, name="take_quiz"),
    path("quiz/<int:quiz_id>/submit/", submit_quiz, name="submit_quiz"),
    path("quiz/<int:quiz_id>/result/", result, name="result"),
    path("manage/", manage_quizzes, name="manage_quizzes"),
    path("manage/quiz/add/", manage_quiz_form, name="manage_quiz_add"),
    path("manage/quiz/<int:quiz_id>/edit/", manage_quiz_form, name="manage_quiz_edit"),
    path("question/<int:question_id>/delete/", delete_question, name="delete_question"),
    path("quiz/<int:quiz_id>/delete/", delete_quiz, name="delete_quiz"),
    path("manage/quiz/<int:quiz_id>/questions/", manage_questions, name="manage_questions"),
    path('manage/question/<int:question_id>/options/', manage_options, name='manage_options'),
    path("option/<int:option_id>/delete/", delete_option, name="delete_option"),
]
