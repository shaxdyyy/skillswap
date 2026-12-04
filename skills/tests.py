from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import User, Skill, SkillEntry, Listing, Booking, Session, Block, Feedback
from . import services

class SkillSwapTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user('alpha', email='alpha@example.com', password='Learning!2026', first_name='Alpha', college='College A')
        self.b = User.objects.create_user('beta', email='beta@example.com', password='Learning!2026', first_name='Beta', college='College B')
        self.c = User.objects.create_user('outsider', email='out@example.com', password='Learning!2026', college='College C')
        self.python = Skill.objects.create(name='Python', category='Programming')
        self.design = Skill.objects.create(name='Design', category='Creative')
        for user, skill, kind in [(self.a,self.python,'teach'),(self.a,self.design,'learn'),(self.b,self.design,'teach'),(self.b,self.python,'learn')]:
            SkillEntry.objects.create(user=user, skill=skill, kind=kind, level=2)
        self.listing = Listing.objects.create(teacher=self.b, skill=self.design, title='Learn design', description='A practical lesson', price='299.00')
        self.client.force_login(self.a)
    def swap(self):
        return services.create_booking(self.a, self.b, mode='swap', message='Let us learn together.', offered=self.python, wanted=self.design)
    def paid(self):
        return services.create_booking(self.a, self.b, mode='paid', message='I want to learn.', listing=self.listing)
    def accepted(self):
        b = self.swap()
        return services.booking_action(b.pk, self.b, 'accept')
    def confirmed(self):
        b = self.accepted()
        s = services.propose_session(b.pk, self.a, timezone.now() + timedelta(days=2), 'Campus library')
        return services.session_action(s.pk, self.b, 'confirm')
    def completed(self):
        s = self.confirmed()
        Session.objects.filter(pk=s.pk).update(starts_at=timezone.now()-timedelta(hours=2), ends_at=timezone.now()-timedelta(hours=1))
        services.session_action(s.pk, self.a, 'complete')
        return services.session_action(s.pk, self.b, 'complete')
    def test_reciprocal_matching_across_colleges(self):
        matches = services.recommendations(self.a)
        self.assertEqual([m['partner'].pk for m in matches], [self.b.pk])
        self.assertEqual(matches[0]['gives'], [self.design])
        self.assertEqual(matches[0]['gets'], [self.python])
    def test_one_way_skill_does_not_claim_mutual_match(self):
        self.b.skill_entries.filter(kind='learn').delete()
        self.assertEqual(services.recommendations(self.a), [])
    def test_duplicate_pending_request_in_either_direction(self):
        self.swap()
        with self.assertRaises(ValidationError):
            services.create_booking(self.b,self.a,mode='swap',message='Hello',offered=self.design,wanted=self.python)
    def test_cannot_request_yourself(self):
        with self.assertRaises(ValidationError):
            services.create_booking(self.a,self.a,mode='swap',message='Hi',offered=self.python,wanted=self.design)
    def test_only_recipient_accepts_request(self):
        b = self.swap()
        with self.assertRaises(ValidationError): services.booking_action(b.pk,self.a,'accept')
        with self.assertRaises(PermissionDenied): services.booking_action(b.pk,self.c,'accept')
        self.assertEqual(services.booking_action(b.pk,self.b,'accept').status,'accepted')
    def test_block_prevents_discovery_request_and_messages(self):
        Block.objects.create(blocker=self.b, blocked=self.a)
        self.assertEqual(services.recommendations(self.a), [])
        with self.assertRaises(ValidationError): self.swap()
        self.assertEqual(self.client.get(reverse('student',args=[self.b.pk])).status_code,404)
    def test_paid_booking_takes_price_snapshot(self):
        b = self.paid()
        self.listing.price = Decimal('499.00')
        self.listing.save()
        b.refresh_from_db()
        self.assertEqual(b.price,Decimal('299.00'))
    def test_cannot_book_inactive_listing(self):
        self.listing.active = False
        self.listing.save()
        with self.assertRaises(ValidationError): self.paid()
    def test_payment_requires_both_learner_and_tutor(self):
        b = self.paid()
        with self.assertRaises(ValidationError): services.booking_action(b.pk,self.b,'payment_received')
        services.booking_action(b.pk,self.b,'accept')
        with self.assertRaises(ValidationError): services.booking_action(b.pk,self.b,'payment_sent')
        services.booking_action(b.pk,self.a,'payment_sent')
        with self.assertRaises(ValidationError): services.booking_action(b.pk,self.a,'payment_received')
        self.assertEqual(services.booking_action(b.pk,self.b,'payment_received').payment_status,'received')
    def test_proposer_cannot_confirm_own_time(self):
        b=self.accepted()
        s=services.propose_session(b.pk,self.a,timezone.now()+timedelta(days=1),'Library')
        with self.assertRaises(ValidationError): services.session_action(s.pk,self.a,'confirm')
    def test_schedule_rejects_past_time(self):
        b=self.accepted()
        with self.assertRaises(ValidationError): services.propose_session(b.pk,self.a,timezone.now()-timedelta(hours=1),'Library')
    def test_schedule_prevents_overlap_for_both_students(self):
        s=self.confirmed()
        paid=self.paid()
        services.booking_action(paid.pk,self.b,'accept')
        with self.assertRaises(ValidationError): services.propose_session(paid.pk,self.b,s.starts_at+timedelta(minutes=15),'Library')
        adjacent=services.propose_session(paid.pk,self.a,s.ends_at,'Library')
        self.assertEqual(services.session_action(adjacent.pk,self.b,'confirm').status,'confirmed')
    def test_completion_requires_session_end_and_both_confirmations(self):
        s=self.confirmed()
        with self.assertRaises(ValidationError): services.session_action(s.pk,self.a,'complete')
        Session.objects.filter(pk=s.pk).update(ends_at=timezone.now()-timedelta(minutes=1))
        self.assertEqual(services.session_action(s.pk,self.a,'complete').status,'confirmed')
        self.assertEqual(services.session_action(s.pk,self.b,'complete').status,'completed')
    def test_reviews_only_after_completed_session_and_once(self):
        s=self.confirmed()
        with self.assertRaises(ValidationError): services.leave_feedback(s.pk,self.a,5,'Great lesson')
        Session.objects.filter(pk=s.pk).update(status='completed')
        review=services.leave_feedback(s.pk,self.a,5,'Great lesson')
        self.assertEqual(review.reviewed_user,self.b)
        with self.assertRaises(ValidationError): services.leave_feedback(s.pk,self.a,4,'Again')
        with self.assertRaises(PermissionDenied): services.leave_feedback(s.pk,self.c,5,'Wrong person')
    def test_rating_bounds(self):
        s=self.completed()
        with self.assertRaises(ValidationError): services.leave_feedback(s.pk,self.a,6,'Out of range')
    def test_cancel_booking_cancels_confirmed_session(self):
        s=self.confirmed()
        services.booking_action(s.booking_id,self.a,'cancel')
        s.refresh_from_db()
        self.assertEqual(s.status,'cancelled')
    def test_messages_and_booking_are_private(self):
        b=self.accepted()
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(reverse('booking',args=[b.pk])).status_code,403)
        self.assertEqual(self.client.post(reverse('booking',args=[b.pk]),{'action':'message','body':'Unauthorized'}).status_code,403)
        self.assertEqual(b.messages.count(),0)
    def test_messages_escape_html(self):
        b=self.accepted()
        url=reverse('booking',args=[b.pk])
        self.client.post(url,{'action':'message','body':'<script>alert(1)</script>'})
        response=self.client.get(url)
        self.assertContains(response,'&lt;script&gt;alert(1)&lt;/script&gt;')
        self.assertNotContains(response,'<script>alert(1)</script>')
    def test_cannot_edit_another_tutors_listing(self):
        self.assertEqual(self.client.get(reverse('listing_edit',args=[self.listing.pk])).status_code,404)
    def test_session_calendar_is_private(self):
        s=self.confirmed()
        url=reverse('calendar',args=[s.pk])
        response=self.client.get(url)
        self.assertContains(response,'BEGIN:VCALENDAR')
        self.assertContains(response,'DTSTART:')
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(url).status_code,403)
    def test_public_profile_never_exposes_email(self):
        self.client.logout()
        response=self.client.get(reverse('student',args=[self.b.pk]))
        self.assertContains(response,'College B')
        self.assertNotContains(response,self.b.email)
    def test_core_pages_render(self):
        for name in ['home','about','dashboard','discover','marketplace','profile_edit','requests','sessions','earnings','notifications','listing_new']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code,200)
        self.assertEqual(self.client.get(reverse('swap_request',args=[self.b.pk])).status_code,200)
        self.assertEqual(self.client.get(reverse('paid_request',args=[self.listing.pk])).status_code,200)
    def test_staff_dashboard_restricted(self):
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code,302)
        self.a.is_staff=True
        self.a.save()
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code,200)
    def test_post_actions_require_csrf(self):
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.a)
        self.assertEqual(client.post(reverse('add_skill'),{}).status_code,403)
        self.assertEqual(client.get(reverse('logout')).status_code,405)
    def test_login_throttles_failed_attempts(self):
        self.client.logout()
        for _ in range(8): self.client.post(reverse('login'),{'username':'alpha','password':'wrong'})
        response=self.client.post(reverse('login'),{'username':'alpha','password':'Learning!2026'})
        self.assertContains(response,'Too many attempts')
    def test_login_rejects_external_redirect(self):
        self.client.logout()
        response=self.client.post(reverse('login'),{'username':'alpha','password':'Learning!2026','next':'https://example.com/steal'})
        self.assertRedirects(response,reverse('dashboard'))
    def test_password_reset_response_does_not_reveal_account(self):
        self.client.logout()
        a=self.client.post(reverse('password_reset'),{'email':'alpha@example.com'})
        b=self.client.post(reverse('password_reset'),{'email':'missing@example.com'})
        self.assertEqual(a.status_code,b.status_code)
        self.assertEqual(a.url,b.url)
