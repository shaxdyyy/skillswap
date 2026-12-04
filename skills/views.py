import hashlib
from datetime import timedelta
from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as sign_in, logout as sign_out
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q, Avg, Sum, Count
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .models import User, Skill, SkillEntry, Listing, Booking, Session, Feedback, Message, Notification, Block, Report, LoginAttempt
from .forms import RegistrationForm, ProfileForm, SkillForm, ListingForm, SwapForm, RequestForm, SessionForm, FeedbackForm
from . import services

def home(request):
    return render(request, 'home.html', {'featured': Listing.objects.filter(active=True, teacher__is_active=True).select_related('teacher', 'skill')[:3],
        'student_count': User.objects.filter(is_active=True, is_staff=False).count(), 'skill_count': Skill.objects.count()})

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            key = hashlib.sha256(('signup:' + request.META.get('REMOTE_ADDR', '')).encode()).hexdigest()
            limit, _ = LoginAttempt.objects.select_for_update().get_or_create(key=key, defaults={'first_at': timezone.now()})
            if limit.first_at < timezone.now() - timedelta(hours=1):
                limit.first_at, limit.count = timezone.now(), 0
            if limit.count >= 15:
                form.add_error(None, 'Too many registrations. Please try again later.')
            else:
                try:
                    with transaction.atomic():
                        user = form.save()
                        user.color = user.pk % 6
                        user.save(update_fields=['color'])
                    limit.count += 1
                    limit.save()
                    sign_in(request, user)
                    messages.success(request, 'Welcome to SkillSwap! Add what you can teach and what you want to learn.')
                    return redirect('profile_edit')
                except IntegrityError:
                    form.add_error(None, 'That username or email is already registered.')
    return render(request, 'auth.html', {'form': form, 'kind': 'register'})

def login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST':
        key = hashlib.sha256(('login:' + request.POST.get('username', '').strip().lower()).encode()).hexdigest()
        with transaction.atomic():
            attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(key=key, defaults={'first_at': timezone.now()})
            if attempt.first_at < timezone.now() - timedelta(minutes=15):
                attempt.count, attempt.first_at = 0, timezone.now()
            if attempt.count >= 8:
                form.add_error(None, 'Too many attempts. Please try again in 15 minutes.')
            elif form.is_valid():
                attempt.delete()
                sign_in(request, form.get_user())
                target = request.POST.get('next', '')
                return redirect(target if target and url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()) else 'dashboard')
            else:
                attempt.count += 1
            if attempt.pk:
                attempt.save()
    return render(request, 'auth.html', {'form': form, 'kind': 'login', 'next': request.GET.get('next', '')})

@require_POST
def logout(request):
    sign_out(request)
    return redirect('home')

@login_required
def dashboard(request):
    bookings = Booking.objects.filter(Q(sender=request.user) | Q(recipient=request.user))
    sessions = Session.objects.filter(booking__in=bookings)
    return render(request, 'dashboard.html', {'matches': services.recommendations(request.user)[:3],
        'upcoming': sessions.filter(status__in=['confirmed', 'proposed'], ends_at__gte=timezone.now()).select_related('booking__sender', 'booking__recipient')[:3],
        'completed': sessions.filter(status='completed').count(),
        'connections': bookings.filter(status='accepted').count(),
        'pending': bookings.filter(status='pending', recipient=request.user).count(),
        'teaching': request.user.skill_entries.filter(kind='teach').select_related('skill'),
        'learning': request.user.skill_entries.filter(kind='learn').select_related('skill'),
        'featured': visible_listings(request).exclude(teacher=request.user)[:3]})

def excluded_students(request):
    if not request.user.is_authenticated:
        return set()
    ids = set(Block.objects.filter(blocker=request.user).values_list('blocked_id', flat=True))
    ids.update(Block.objects.filter(blocked=request.user).values_list('blocker_id', flat=True))
    return ids

def visible_listings(request):
    return Listing.objects.filter(active=True, teacher__is_active=True).exclude(teacher_id__in=excluded_students(request)).select_related('teacher', 'skill')

def discover(request):
    q, category = request.GET.get('q', '').strip(), request.GET.get('category', '')
    users = User.objects.filter(is_active=True, is_staff=False, skill_entries__kind='teach').exclude(pk__in=excluded_students(request)).distinct()
    if request.user.is_authenticated:
        users = users.exclude(pk=request.user.pk)
    if q:
        users = users.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(college__icontains=q) | Q(skill_entries__skill__name__icontains=q)).distinct()
    if category:
        users = users.filter(skill_entries__skill__category=category).distinct()
    users = users.prefetch_related('skill_entries__skill').annotate(stars=Avg('reviews_received__rating')).order_by('first_name', 'pk')
    matched = {m['partner'].pk: m for m in services.recommendations(request.user)} if request.user.is_authenticated else {}
    if request.GET.get('matched') == '1':
        users = users.filter(pk__in=matched)
    page = Paginator(users, 9).get_page(request.GET.get('page'))
    cards = [{'partner': u, 'gives': [e.skill for e in u.skill_entries.all() if e.kind == 'teach'],
              'gets': [e.skill for e in u.skill_entries.all() if e.kind == 'learn'], 'match': u.pk in matched} for u in page]
    return render(request, 'discover.html', {'cards': cards, 'page': page, 'q': q, 'category': category,
        'categories': Skill.objects.values_list('category', flat=True).distinct().order_by('category')})

def marketplace(request):
    q, category = request.GET.get('q', '').strip(), request.GET.get('category', '')
    listings = visible_listings(request)
    if q:
        listings = listings.filter(Q(title__icontains=q) | Q(skill__name__icontains=q) | Q(teacher__college__icontains=q))
    if category:
        listings = listings.filter(skill__category=category)
    if request.GET.get('sort') == 'price':
        listings = listings.order_by('price', 'pk')
    elif request.GET.get('sort') == 'price_desc':
        listings = listings.order_by('-price', 'pk')
    return render(request, 'marketplace.html', {'page': Paginator(listings, 9).get_page(request.GET.get('page')),
        'q': q, 'category': category, 'categories': Skill.objects.values_list('category', flat=True).distinct().order_by('category')})

def student(request, pk):
    user = get_object_or_404(User, pk=pk, is_active=True)
    if request.user.is_authenticated and services.blocked(request.user, user):
        raise Http404
    match = next((m for m in services.recommendations(request.user) if m['partner'].pk == pk), None) if request.user.is_authenticated else None
    return render(request, 'student.html', {'student': user, 'match': match,
        'teaching': user.skill_entries.filter(kind='teach').select_related('skill'),
        'learning': user.skill_entries.filter(kind='learn').select_related('skill'),
        'listings': user.listings.filter(active=True).select_related('skill', 'teacher'),
        'reviews': user.reviews_received.select_related('reviewer').order_by('-created_at')[:12],
        'rating': user.reviews_received.aggregate(avg=Avg('rating'))['avg']})

@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your profile has been updated.')
        return redirect('profile_edit')
    return render(request, 'profile_edit.html', {'form': form, 'skill_form': SkillForm(),
        'entries': request.user.skill_entries.select_related('skill'),
        'blocked_students': request.user.blocks.select_related('blocked')})

@login_required
@require_POST
def add_skill(request):
    form = SkillForm(request.POST)
    if form.is_valid():
        e = form.save(commit=False)
        e.user = request.user
        SkillEntry.objects.update_or_create(user=e.user, skill=e.skill, kind=e.kind, defaults={'level': e.level, 'goal': e.goal})
        messages.success(request, 'Skill saved. Your recommendations have been refreshed.')
    else:
        messages.error(request, 'Please select a valid skill and proficiency level.')
    return redirect('profile_edit')

@login_required
@require_POST
def remove_skill(request, pk):
    get_object_or_404(SkillEntry, pk=pk, user=request.user).delete()
    return redirect('profile_edit')

@login_required
def listing_edit(request, pk=None):
    listing = get_object_or_404(Listing, pk=pk, teacher=request.user) if pk else None
    form = ListingForm(request.POST or None, instance=listing)
    if request.method == 'POST' and form.is_valid():
        l = form.save(commit=False)
        l.teacher = request.user
        l.save()
        SkillEntry.objects.get_or_create(user=request.user, skill=l.skill, kind='teach', defaults={'level': 2})
        messages.success(request, 'Your lesson listing has been saved.')
        return redirect('earnings')
    return render(request, 'form_page.html', {'form': form, 'title': 'Edit your lesson' if listing else 'Turn your skill into a side income',
        'subtitle': 'Offer a focused one-to-one lesson. You set the price and agree on the schedule.', 'button': 'Save lesson', 'eyebrow': 'TEACH & EARN'})

@login_required
def swap_request(request, pk):
    partner = get_object_or_404(User, pk=pk, is_active=True)
    form = SwapForm(request.POST or None, student=request.user, partner=partner)
    if request.method == 'POST' and form.is_valid():
        try:
            b = services.create_booking(request.user, partner, mode='swap', message=form.cleaned_data['message'],
                offered=form.cleaned_data['offered'].skill, wanted=form.cleaned_data['wanted'].skill, duration=form.cleaned_data['duration'])
            messages.success(request, 'Exchange request sent.')
            return redirect('booking', pk=b.pk)
        except ValidationError as e:
            form.add_error(None, e)
    return render(request, 'form_page.html', {'form': form, 'title': f'Exchange skills with {partner.first_name or partner.username}',
        'subtitle': 'The session time is shared equally between both skills. Agree on your goals before accepting.', 'button': 'Send exchange request', 'eyebrow': 'GIVE A SKILL. GAIN A SKILL.'})

@login_required
def paid_request(request, pk):
    listing = get_object_or_404(Listing.objects.select_related('teacher', 'skill'), pk=pk, active=True, teacher__is_active=True)
    form = RequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            b = services.create_booking(request.user, listing.teacher, mode='paid', message=form.cleaned_data['message'], listing=listing)
            messages.success(request, 'Lesson request sent. Your tutor will confirm before you arrange payment.')
            return redirect('booking', pk=b.pk)
        except ValidationError as e:
            form.add_error(None, e)
    return render(request, 'form_page.html', {'form': form, 'listing': listing, 'title': listing.title,
        'subtitle': f'{listing.duration} minutes with {listing.teacher.display_name} · ₹{listing.price:,.0f} per session',
        'button': 'Request this lesson', 'eyebrow': 'ONE-TO-ONE LEARNING'})

@login_required
def requests(request):
    qs = Booking.objects.filter(Q(sender=request.user) | Q(recipient=request.user)).select_related('sender', 'recipient', 'wanted_skill', 'offered_skill')
    if request.GET.get('tab') == 'incoming':
        qs = qs.filter(recipient=request.user)
    elif request.GET.get('tab') == 'outgoing':
        qs = qs.filter(sender=request.user)
    return render(request, 'requests.html', {'page': Paginator(qs, 15).get_page(request.GET.get('page'))})

@login_required
def booking(request, pk):
    b = get_object_or_404(Booking.objects.select_related('sender', 'recipient', 'wanted_skill', 'offered_skill'), pk=pk)
    services.require_participant(b, request.user)
    session_form, review_form = SessionForm(), FeedbackForm()
    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action in ('accept', 'decline', 'cancel', 'payment_sent', 'payment_received'):
                services.booking_action(b.pk, request.user, action)
            elif action == 'schedule':
                session_form = SessionForm(request.POST)
                if session_form.is_valid():
                    services.propose_session(b.pk, request.user, session_form.cleaned_data['starts_at'], session_form.cleaned_data['location'])
                else:
                    raise ValidationError('Please enter a valid date, time and venue.')
            elif action and action.startswith('session_'):
                if not hasattr(b, 'session'):
                    raise ValidationError('No session has been scheduled yet.')
                services.session_action(b.session.pk, request.user, action.removeprefix('session_'))
            elif action == 'review':
                review_form = FeedbackForm(request.POST)
                if review_form.is_valid() and hasattr(b, 'session'):
                    services.leave_feedback(b.session.pk, request.user, **review_form.cleaned_data)
                else:
                    raise ValidationError('Please enter a rating and review for a completed session.')
            elif action == 'message':
                body = request.POST.get('body', '').strip()
                if b.status != 'accepted' or services.blocked(b.sender, b.recipient) or not 1 <= len(body) <= 2000:
                    raise ValidationError('Send a message of up to 2,000 characters on an accepted request.')
                Message.objects.create(booking=b, sender=request.user, body=body)
                services.notify(services.other_student(b, request.user), f'{request.user.display_name} sent you a message.', b)
            else:
                raise ValidationError('Unknown action.')
            messages.success(request, 'Saved successfully.')
            return redirect('booking', pk=b.pk)
        except ValidationError as e:
            messages.error(request, ' '.join(e.messages))
    s = getattr(b, 'session', None)
    return render(request, 'booking.html', {'b': b, 'partner': services.other_student(b, request.user), 's': s,
        'session_form': session_form, 'review_form': review_form, 'now': timezone.now(),
        'already_reviewed': bool(s and s.reviews.filter(reviewer=request.user).exists()),
        'done_confirmed': bool(s and s.confirmed_done.filter(pk=request.user.pk).exists()),
        'thread': b.messages.select_related('sender'), 'is_blocked': services.blocked(b.sender, b.recipient)})

@login_required
def sessions(request):
    qs = Session.objects.filter(Q(booking__sender=request.user) | Q(booking__recipient=request.user)).select_related('booking__sender', 'booking__recipient').order_by('starts_at')
    tab = request.GET.get('tab', 'upcoming')
    qs = qs.filter(status__in=['proposed', 'confirmed'], ends_at__gte=timezone.now()) if tab == 'upcoming' else qs.exclude(status__in=['proposed', 'confirmed'], ends_at__gte=timezone.now())
    return render(request, 'sessions.html', {'page': Paginator(qs, 15).get_page(request.GET.get('page')), 'tab': tab})

@login_required
def calendar(request, pk):
    s = get_object_or_404(Session.objects.select_related('booking'), pk=pk, status='confirmed')
    services.require_participant(s.booking, request.user)
    def escaped(value):
        return value.replace('\\', '\\\\').replace('\r', '').replace('\n', '\\n').replace(',', '\\,').replace(';', '\\;')
    from datetime import timezone as dt_timezone
    date = lambda d: d.astimezone(dt_timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//SkillSwap//Learning//EN', 'BEGIN:VEVENT',
        f'UID:skillswap-{s.pk}@skillswap', f'DTSTAMP:{date(timezone.now())}', f'DTSTART:{date(s.starts_at)}',
        f'DTEND:{date(s.ends_at)}', f'SUMMARY:{escaped(s.booking.title)}', f'LOCATION:{escaped(s.location)}', 'END:VEVENT', 'END:VCALENDAR', '']
    response = HttpResponse('\r\n'.join(lines), content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="skillswap-session-{s.pk}.ics"'
    return response

@login_required
def earnings(request):
    sales = Booking.objects.filter(recipient=request.user, mode='paid').select_related('sender')
    received = sales.filter(payment_status='received').aggregate(total=Sum('price'))['total'] or Decimal('0.00')
    awaiting = sales.filter(status='accepted', payment_status__in=['unpaid', 'reported']).aggregate(total=Sum('price'))['total'] or Decimal('0.00')
    return render(request, 'earnings.html', {'listings': request.user.listings.select_related('skill', 'teacher'),
        'sales': sales[:20], 'received': received, 'awaiting': awaiting})

@login_required
def notifications(request):
    if request.method == 'POST':
        request.user.notifications.filter(read=False).update(read=True)
        return redirect('notifications')
    return render(request, 'notifications.html', {'page': Paginator(request.user.notifications.all(), 30).get_page(request.GET.get('page'))})

@login_required
@require_POST
def safety_action(request, pk):
    target = get_object_or_404(User, pk=pk, is_active=True)
    if target.pk == request.user.pk:
        raise Http404
    if request.POST.get('action') == 'block':
        Block.objects.get_or_create(blocker=request.user, blocked=target)
        messages.success(request, 'Student blocked. Manage blocked students in your profile.')
    elif request.POST.get('action') == 'unblock':
        Block.objects.filter(blocker=request.user, blocked=target).delete()
        messages.success(request, 'Student unblocked.')
    elif request.POST.get('action') == 'report':
        reason = request.POST.get('reason', '').strip()
        if 5 <= len(reason) <= 1500:
            Report.objects.create(reporter=request.user, subject=target, reason=reason)
            messages.success(request, 'Your report has been sent to the administrators.')
        else:
            messages.error(request, 'Please describe the issue in 5–1,500 characters.')
    return redirect('profile_edit')

@user_passes_test(lambda u: u.is_active and u.is_staff)
def admin_dashboard(request):
    return render(request, 'admin_dashboard.html', {'students': User.objects.filter(is_staff=False).count(),
        'listings_count': Listing.objects.filter(active=True).count(), 'bookings_count': Booking.objects.count(),
        'sessions_count': Session.objects.filter(status='completed').count(),
        'reports': Report.objects.filter(resolved=False).select_related('reporter', 'subject')[:30]})

def about(request):
    return render(request, 'about.html')

def health(request):
    from django.db import connection
    try:
        with connection.cursor() as c:
            c.execute('SELECT 1')
        return HttpResponse('skillswap:ok', content_type='text/plain')
    except Exception:
        return HttpResponse('database unavailable', status=503, content_type='text/plain')
