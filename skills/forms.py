from zoneinfo import available_timezones
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, SkillEntry, Listing, Feedback

class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'college', 'password1', 'password2']
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email
    def clean_username(self):
        username = self.cleaned_data['username'].strip().lower()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username
    def clean_first_name(self):
        name = self.cleaned_data['first_name'].strip()
        if not name:
            raise forms.ValidationError('Please enter your first name.')
        return name

class ProfileForm(forms.ModelForm):
    timezone = forms.ChoiceField(choices=[(z, z.replace('_', ' ')) for z in sorted(available_timezones())])
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'college', 'headline', 'bio', 'language', 'timezone', 'availability']
        widgets = {'bio': forms.Textarea(attrs={'rows': 4}),
                   'availability': forms.TextInput(attrs={'placeholder': 'e.g. Weekdays 6–8 PM, weekends after 10 AM'})}

class SkillForm(forms.ModelForm):
    class Meta:
        model = SkillEntry
        fields = ['skill', 'kind', 'level', 'goal']

class ListingForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = ['skill', 'title', 'description', 'price', 'duration', 'mode', 'active']
        labels = {'price': 'Price per session (INR)', 'active': 'Accept new bookings'}
        widgets = {'description': forms.Textarea(attrs={'rows': 5}),
                   'title': forms.TextInput(attrs={'placeholder': 'e.g. Learn Python by building your first project'})}

class RequestForm(forms.Form):
    message = forms.CharField(max_length=1500, widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Introduce yourself and share what you would like to learn.'}))

class SwapForm(RequestForm):
    offered = forms.ModelChoiceField(queryset=SkillEntry.objects.none(), label='I will teach')
    wanted = forms.ModelChoiceField(queryset=SkillEntry.objects.none(), label='I want to learn')
    duration = forms.TypedChoiceField(choices=[(30, '30 minutes'), (60, '60 minutes'), (90, '90 minutes')], coerce=int, initial=60)
    def __init__(self, *args, student, partner, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['offered'].queryset = student.skill_entries.filter(kind='teach', skill_id__in=partner.skill_entries.filter(kind='learn').values('skill_id')).select_related('skill')
        self.fields['wanted'].queryset = student.skill_entries.filter(kind='learn', skill_id__in=partner.skill_entries.filter(kind='teach').values('skill_id')).select_related('skill')
        for name in ['offered', 'wanted']:
            self.fields[name].label_from_instance = lambda e: e.skill.name

class SessionForm(forms.Form):
    starts_at = forms.DateTimeField(label='Date and time (your profile timezone)', widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}), input_formats=['%Y-%m-%dT%H:%M'])
    location = forms.CharField(max_length=400, label='Meeting link or campus venue', widget=forms.TextInput(attrs={'placeholder': 'https://meet.google.com/... or Library, Ghousia College'}))
    def clean_location(self):
        value = self.cleaned_data['location'].strip()
        if '://' in value and not value.lower().startswith('https://'):
            raise forms.ValidationError('Use an HTTPS meeting link or enter a campus venue.')
        return value

class FeedbackForm(forms.ModelForm):
    rating = forms.TypedChoiceField(choices=[(5, '★★★★★ — Excellent'), (4, '★★★★ — Good'), (3, '★★★ — Okay'), (2, '★★ — Could be better'), (1, '★ — Poor')], coerce=int)
    class Meta:
        model = Feedback
        fields = ['rating', 'comment']
        widgets = {'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'What went well? What could be improved?'})}
