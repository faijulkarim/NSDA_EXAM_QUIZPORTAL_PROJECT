from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import Option, Participant, Question, Quiz


class QuizFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("participant", "participant@example.com", "safe-password")
        self.participant = Participant.objects.create(user=self.user, name="Test Participant", student_class="Level 4", age=20, gender="Other", institution="NSDA")
        self.quiz = Quiz.objects.create(title="Python Basics", description="A short test")
        self.question = Question.objects.create(quiz=self.quiz, question="Which keyword defines a function?")
        self.correct = Option.objects.create(question=self.question, option="def", is_correct=True)
        Option.objects.create(question=self.question, option="func", is_correct=False)

    def test_participant_can_submit_quiz_once(self):
        self.client.login(username="participant", password="safe-password")
        response = self.client.post(reverse("submit_quiz", args=[self.quiz.id]), {f"question_{self.question.id}": self.correct.id})
        self.assertRedirects(response, reverse("result", args=[self.quiz.id]))
        result = self.client.get(reverse("result", args=[self.quiz.id]))
        self.assertContains(result, "1 / 1")
        self.assertEqual(self.participant.attempts.count(), 1)
