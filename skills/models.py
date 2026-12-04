from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q

class User(AbstractUser):
    email = models.EmailField(unique=True)
    college = models.CharField(max_length=160)
    headline = models.CharField(max_length=100, blank=True)
    bio = models.TextField(max_length=1200, blank=True)
    language = models.CharField(max_length=50, default='English')
    timezone = models.CharField(max_length=64, default='Asia/Kolkata')
    availability = models.CharField(max_length=180, blank=True)
    color = models.PositiveSmallIntegerField(default=0)
    is_demo = models.BooleanField(default=False)

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def initials(self):
        return ''.join(p[0] for p in self.display_name.split()[:2]).upper()

    def __str__(self):
        return self.display_name

class Skill(models.Model):
    name = models.CharField(max_length=70, unique=True)
    category = models.CharField(max_length=40)
    icon = models.CharField(max_length=20, default='sparkles')
    class Meta:
        ordering = ['name']
    def __str__(self):
        return self.name

class SkillEntry(models.Model):
    KINDS = [('teach', 'I can teach'), ('learn', 'I want to learn')]
    LEVELS = [(1, 'Beginner'), (2, 'Intermediate'), (3, 'Advanced'), (4, 'Experienced')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_entries')
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT)
    kind = models.CharField(max_length=5, choices=KINDS)
    level = models.PositiveSmallIntegerField(choices=LEVELS, default=2)
    goal = models.CharField(max_length=200, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'skill', 'kind'], name='unique_student_skill')]

class Listing(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='listings')
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT)
    title = models.CharField(max_length=110)
    description = models.TextField(max_length=2500)
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal('1.00')), MaxValueValidator(Decimal('50000.00'))])
    duration = models.PositiveSmallIntegerField(choices=[(30, '30 minutes'), (45, '45 minutes'), (60, '60 minutes'), (90, '90 minutes')], default=60)
    mode = models.CharField(max_length=10, choices=[('online', 'Online'), ('campus', 'On campus'), ('both', 'Online or on campus')], default='online')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
    def __str__(self):
        return self.title

class Booking(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_bookings')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_bookings')
    mode = models.CharField(max_length=5, choices=[('swap', 'Skill exchange'), ('paid', 'Paid lesson')])
    offered_skill = models.ForeignKey(Skill, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    wanted_skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name='+')
    listing = models.ForeignKey(Listing, on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=110)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    duration = models.PositiveSmallIntegerField(default=60)
    message = models.TextField(max_length=1500)
    status = models.CharField(max_length=10, choices=[('pending', 'Pending'), ('accepted', 'Accepted'), ('declined', 'Declined'), ('cancelled', 'Cancelled')], default='pending')
    payment_status = models.CharField(max_length=10, choices=[('none', 'Not applicable'), ('unpaid', 'Unpaid'), ('reported', 'Payment reported'), ('received', 'Received')], default='none')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
        constraints = [models.CheckConstraint(condition=~Q(sender=models.F('recipient')), name='booking_different_students')]
    def __str__(self):
        return self.title
    @property
    def participants(self):
        return [self.sender_id, self.recipient_id]

class Session(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='session')
    proposed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='+')
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    location = models.CharField(max_length=400)
    status = models.CharField(max_length=10, choices=[('proposed', 'Awaiting confirmation'), ('confirmed', 'Confirmed'), ('completed', 'Completed'), ('cancelled', 'Cancelled'), ('no_show', 'No-show reported')], default='proposed')
    confirmed_done = models.ManyToManyField(User, blank=True, related_name='completed_sessions')

class Feedback(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_written')
    reviewed_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_received')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=1200)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['session', 'reviewer'], name='one_review_per_student_session'),
                       models.CheckConstraint(condition=Q(rating__gte=1, rating__lte=5), name='valid_review_rating')]

class Message(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['created_at']

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    body = models.CharField(max_length=220)
    url = models.CharField(max_length=200, default='/dashboard/')
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']

class Block(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by')
    class Meta:
        constraints = [models.UniqueConstraint(fields=['blocker', 'blocked'], name='one_block'),
                       models.CheckConstraint(condition=~Q(blocker=models.F('blocked')), name='no_self_block')]

class Report(models.Model):
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='+')
    subject = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports')
    reason = models.TextField(max_length=1500)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class LoginAttempt(models.Model):
    key = models.CharField(max_length=64, unique=True)
    count = models.PositiveIntegerField(default=0)
    first_at = models.DateTimeField()
