from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

class CustomSignupForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, help_text='Enter your Real Name')
    last_name = forms.CharField(max_length=30, required=True)
    phone_number = forms.CharField(max_length=15, required=True, help_text='Enter Active Mobile Number')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'phone_number')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        # Note: Default User model lo phone field undadu, 
        # So manam ippatiki last_name thone manage cheddam leda Profile model create cheyali.
        if commit:
            user.save()
        return user