from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.db.models import Q, Avg
from django.utils import timezone
from .models import User, SkillEntry, Booking, Session, Notification, Block, Feedback

def blocked(a, b):
    return Block.objects.filter(Q(blocker=a, blocked=b) | Q(blocker=b, blocked=a)).exists()

def notify(user, text, booking=None):
    Notification.objects.create(user=user, body=text[:220], url=f'/requests/{booking.pk}/' if booking else '/dashboard/')

def lock_students(ids):
    list(User.objects.select_for_update().filter(pk__in=sorted(ids)).order_by('pk'))

def require_participant(booking, user):
    if user.pk not in booking.participants:
        raise PermissionDenied

def other_student(booking, user):
    return booking.recipient if user.pk == booking.sender_id else booking.sender

def recommendations(user):
    entries = list(user.skill_entries.select_related('skill'))
    teach = {e.skill_id for e in entries if e.kind == 'teach'}
    learn = {e.skill_id for e in entries if e.kind == 'learn'}
    excluded = set(Block.objects.filter(blocker=user).values_list('blocked_id', flat=True))
    excluded.update(Block.objects.filter(blocked=user).values_list('blocker_id', flat=True))
    candidates = User.objects.filter(is_active=True, skill_entries__skill_id__in=learn,
                                    skill_entries__kind='teach').exclude(pk__in=excluded | {user.pk}).distinct()
    candidates = candidates.prefetch_related('skill_entries__skill').annotate(stars=Avg('reviews_received__rating'))
    ranked = []
    for partner in candidates:
        pe = list(partner.skill_entries.all())
        gives = [e.skill for e in pe if e.kind == 'teach' and e.skill_id in learn]
        gets = [e.skill for e in pe if e.kind == 'learn' and e.skill_id in teach]
        if not gets:
            continue
        # Transparent ranking points, never presented as an AI confidence percentage.
        points = 10 * (len(gives) + len(gets)) + (3 if partner.language.lower() == user.language.lower() else 0)
        ranked.append({'partner': partner, 'gives': gives, 'gets': gets, 'points': points})
    return sorted(ranked, key=lambda p: (-p['points'], p['partner'].pk))

@transaction.atomic
def create_booking(sender, recipient, *, mode, message, offered=None, wanted=None, listing=None, duration=60):
    lock_students([sender.pk, recipient.pk])
    if sender.pk == recipient.pk or not recipient.is_active or blocked(sender, recipient):
        raise ValidationError('This student is not available for a request.')
    if Booking.objects.filter(Q(sender=sender, recipient=recipient) | Q(sender=recipient, recipient=sender),
                              status='pending', mode=mode).exists():
        raise ValidationError('You already have a pending request with this student. Open it from Requests.')
    if mode == 'swap':
        checks = [(sender, offered, 'teach'), (sender, wanted, 'learn'), (recipient, wanted, 'teach'), (recipient, offered, 'learn')]
        if any(not SkillEntry.objects.filter(user=u, skill=s, kind=k).exists() for u, s, k in checks):
            raise ValidationError('Choose skills both students have listed for this exchange.')
        title, price, payment = f'{offered.name} × {wanted.name}', Decimal('0.00'), 'none'
    elif mode == 'paid':
        if not listing or not listing.active or listing.teacher_id != recipient.pk:
            raise ValidationError('This lesson is no longer available.')
        wanted, offered = listing.skill, None
        title, price, duration, payment = listing.title, listing.price, listing.duration, 'unpaid'
    else:
        raise ValidationError('Choose a valid booking type.')
    b = Booking.objects.create(sender=sender, recipient=recipient, mode=mode, message=message,
        offered_skill=offered, wanted_skill=wanted, listing=listing, title=title,
        price=price, duration=duration, payment_status=payment)
    notify(recipient, f'{sender.display_name} sent you a {"skill exchange" if mode == "swap" else "lesson"} request.', b)
    return b

@transaction.atomic
def booking_action(booking_id, user, action):
    b = Booking.objects.select_for_update().select_related('sender', 'recipient').get(pk=booking_id)
    require_participant(b, user)
    if action in ('accept', 'decline'):
        if user.pk != b.recipient_id or b.status != 'pending':
            raise ValidationError('Only the recipient can respond to a pending request.')
        if action == 'accept' and blocked(b.sender, b.recipient):
            raise ValidationError('This request cannot be accepted while either student is blocked.')
        b.status = 'accepted' if action == 'accept' else 'declined'
    elif action == 'cancel':
        if b.status not in ('pending', 'accepted') or hasattr(b, 'session') and b.session.status == 'completed':
            raise ValidationError('This request cannot be cancelled.')
        b.status = 'cancelled'
        Session.objects.filter(booking=b, status__in=['proposed', 'confirmed']).update(status='cancelled')
    elif action == 'payment_sent':
        if user.pk != b.sender_id or b.mode != 'paid' or b.status != 'accepted' or b.payment_status != 'unpaid':
            raise ValidationError('Payment can only be reported by the learner on an accepted paid lesson.')
        b.payment_status = 'reported'
    elif action == 'payment_received':
        if user.pk != b.recipient_id or b.mode != 'paid' or b.status != 'accepted' or b.payment_status != 'reported':
            raise ValidationError('Only the tutor can confirm a payment the learner has reported.')
        b.payment_status = 'received'
    else:
        raise ValidationError('Unknown action.')
    b.save(update_fields=['status', 'payment_status'])
    notify(other_student(b, user), f'{user.display_name}: {action.replace("_", " ")} — {b.title}', b)
    return b

def check_conflict(b, start, end, exclude=None):
    conflicts = Session.objects.filter(status='confirmed', starts_at__lt=end, ends_at__gt=start).filter(
        Q(booking__sender_id__in=b.participants) | Q(booking__recipient_id__in=b.participants))
    if exclude:
        conflicts = conflicts.exclude(pk=exclude)
    if conflicts.exists():
        raise ValidationError('One of you already has a confirmed session at this time. Please choose another slot.')

@transaction.atomic
def propose_session(booking_id, user, start, location):
    b = Booking.objects.select_for_update().select_related('sender', 'recipient').get(pk=booking_id)
    require_participant(b, user)
    lock_students(b.participants)
    if b.status != 'accepted' or blocked(b.sender, b.recipient):
        raise ValidationError('Accept the request before scheduling a session.')
    if start <= timezone.now() or start > timezone.now() + timedelta(days=180):
        raise ValidationError('Choose a future time within the next 180 days.')
    old = Session.objects.filter(booking=b).first()
    if old and old.status not in ('cancelled', 'proposed'):
        raise ValidationError('Cancel the existing session before proposing another time.')
    end = start + timedelta(minutes=b.duration)
    check_conflict(b, start, end, old.pk if old else None)
    s, _ = Session.objects.update_or_create(booking=b, defaults={'proposed_by': user, 'starts_at': start,
        'ends_at': end, 'location': location, 'status': 'proposed'})
    s.confirmed_done.clear()
    notify(other_student(b, user), f'{user.display_name} proposed a session time. Please confirm it.', b)
    return s

@transaction.atomic
def session_action(session_id, user, action):
    s = Session.objects.select_for_update().select_related('booking__sender', 'booking__recipient').get(pk=session_id)
    b = s.booking
    require_participant(b, user)
    lock_students(b.participants)
    if b.status != 'accepted':
        raise ValidationError('This booking is no longer active.')
    if action == 'confirm':
        if s.status != 'proposed' or s.proposed_by_id == user.pk or s.starts_at <= timezone.now():
            raise ValidationError('Only the other student can confirm a future proposed session.')
        if blocked(b.sender, b.recipient):
            raise ValidationError('This student is blocked.')
        check_conflict(b, s.starts_at, s.ends_at, s.pk)
        s.status = 'confirmed'
    elif action == 'cancel':
        if s.status not in ('proposed', 'confirmed'):
            raise ValidationError('This session cannot be cancelled.')
        s.status = 'cancelled'
    elif action == 'complete':
        if s.status != 'confirmed' or s.ends_at > timezone.now():
            raise ValidationError('You can confirm completion after the session ends.')
        s.confirmed_done.add(user)
        if s.confirmed_done.count() == 2:
            s.status = 'completed'
    elif action == 'no_show':
        if s.status != 'confirmed' or s.ends_at > timezone.now():
            raise ValidationError('A no-show can only be reported after the session ends.')
        s.status = 'no_show'
    else:
        raise ValidationError('Unknown session action.')
    s.save(update_fields=['status'])
    notify(other_student(b, user), f'{user.display_name}: session {action.replace("_", " ")}.', b)
    return s

@transaction.atomic
def leave_feedback(session_id, user, rating, comment):
    s = Session.objects.select_for_update().select_related('booking__sender', 'booking__recipient').get(pk=session_id)
    require_participant(s.booking, user)
    if s.status != 'completed':
        raise ValidationError('Both students must confirm completion before leaving a review.')
    if Feedback.objects.filter(session=s, reviewer=user).exists():
        raise ValidationError('You have already reviewed this session.')
    review = Feedback(session=s, reviewer=user, reviewed_user=other_student(s.booking, user), rating=rating, comment=comment)
    review.full_clean()
    review.save()
    return review
