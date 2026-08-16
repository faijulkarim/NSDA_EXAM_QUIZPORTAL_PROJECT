from django import forms
from django.contrib.auth.models import User
from Quiz_app.models import *

class RegistrationForm(forms.Form):
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="Confirm password")

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already in use.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("That email is already registered.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("confirm_password") and cleaned["password"] != cleaned["confirm_password"]:
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned


class ParticipantForm(forms.ModelForm):
    class Meta:
        model = Participant
        fields = ("name", "student_class", "age", "gender", "institution")
        widgets = {"age": forms.NumberInput(attrs={"min": 1, "max": 120})}


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ("title", "description", "is_active")


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ("question",)
        widgets = {"question": forms.Textarea(attrs={"rows": 3})}


class OptionForm(forms.ModelForm):
    class Meta:
        model = Option
        fields = ("option", "is_correct")


