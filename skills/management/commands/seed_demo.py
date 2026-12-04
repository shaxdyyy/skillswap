from django.core.management.base import BaseCommand
from django.db import transaction
from skills.models import Skill, User, SkillEntry, Listing

CATALOG = [
 ('Python', 'Programming', 'code'), ('JavaScript', 'Programming', 'code'), ('Web Development', 'Programming', 'code'),
 ('SQL', 'Programming', 'code'), ('C++', 'Programming', 'code'), ('Data Analysis', 'Programming', 'code'),
 ('Graphic Design', 'Design & Creative', 'design'), ('UI/UX Design', 'Design & Creative', 'design'),
 ('Photoshop', 'Design & Creative', 'design'), ('Video Editing', 'Design & Creative', 'video'),
 ('Photography', 'Design & Creative', 'design'), ('Guitar', 'Music & Arts', 'music'),
 ('Piano', 'Music & Arts', 'music'), ('Singing', 'Music & Arts', 'music'),
 ('Spoken English', 'Languages', 'globe'), ('Hindi', 'Languages', 'globe'), ('Kannada', 'Languages', 'globe'),
 ('Public Speaking', 'Career & Communication', 'chat'), ('Excel', 'Career & Communication', 'grid'),
 ('Resume Writing', 'Career & Communication', 'book'), ('Mathematics', 'Academics', 'book'),
 ('Robotics', 'Academics', 'code'), ('Presentation Design', 'Design & Creative', 'design'), ('Digital Marketing', 'Career & Communication', 'globe')]

class Command(BaseCommand):
    help = 'Create a skill catalogue and clearly labelled sample profiles. Never overwrites real profiles.'
    def add_arguments(self, parser):
        parser.add_argument('--catalog-only', action='store_true')
        parser.add_argument('--with-logins', action='store_true', help='Enable the documented LOCAL demo passwords on sample accounts.')
    @transaction.atomic
    def handle(self, *args, **options):
        for name, category, icon in CATALOG:
            Skill.objects.get_or_create(name=name, defaults={'category': category, 'icon': icon})
        if options['catalog_only']:
            self.stdout.write(self.style.SUCCESS('Skill catalogue ready.'))
            return
        profiles = [
            ('arjun', 'Arjun', 'Rao', 0, 'Python', 'Graphic Design', 'I turn complex problems into small, practical steps.', 'Sample Engineering College, Bengaluru'),
            ('sara', 'Sara', 'Ahmed', 3, 'Graphic Design', 'Python', 'Making things useful, thoughtful, and a little more beautiful.', 'Sample Design Institute, Mysuru'),
            ('meera', 'Meera', 'Nair', 2, 'Guitar', 'Python', 'Songs, strings, and the joy of finally getting that chord right.', 'Sample Arts College, Chennai'),
            ('kabir', 'Kabir', 'Shah', 1, 'Video Editing', 'Graphic Design', 'I help first-time creators tell better stories.', 'Sample Media College, Pune'),
            ('riya', 'Riya', 'Patel', 4, 'Spoken English', 'Video Editing', 'A friendly space to speak with more confidence.', 'Sample Commerce College, Mumbai'),
            ('dev', 'Dev', 'Kumar', 5, 'UI/UX Design', 'JavaScript', 'Curious about the little details that make a product feel right.', 'Sample Technology College, Hyderabad'),
            ('aisha', 'Aisha', 'Khan', 3, 'JavaScript', 'UI/UX Design', 'Building for the web, learning from everyone.', 'Sample Engineering College, Delhi'),
            ('neel', 'Neel', 'Joshi', 2, 'Excel', 'Public Speaking', 'Spreadsheets that save you time, one formula at a time.', 'Sample Business College, Bengaluru'),
            ('tara', 'Tara', 'Reddy', 1, 'Public Speaking', 'Excel', 'Your ideas deserve to be heard. Let’s work on the confidence.', 'Sample Arts College, Hyderabad')]
        students = {}
        for handle, first, last, color, teach, learn, bio, college in profiles:
            u, created = User.objects.get_or_create(username='demo_' + handle, defaults={
                'first_name': first, 'last_name': last, 'email': f'{handle}@skillswap.example', 'college': college,
                'headline': bio, 'bio': bio + ' This is a sample profile created to demonstrate SkillSwap.',
                'color': color, 'is_demo': True, 'availability': 'Weekdays 6–8 PM; weekends after 10 AM', 'language': 'English'})
            if not u.is_demo:
                continue
            if created:
                u.set_unusable_password()
            if options['with_logins']:
                u.set_password('LearnTogether!2026')
            if created or options['with_logins']:
                u.save()
            SkillEntry.objects.get_or_create(user=u, skill=Skill.objects.get(name=teach), kind='teach', defaults={'level': 3})
            SkillEntry.objects.get_or_create(user=u, skill=Skill.objects.get(name=learn), kind='learn', defaults={'level': 1, 'goal': 'Build confidence through a hands-on first project.'})
            students[handle] = u
        lessons = [
            ('arjun', 'Python', 'Your first Python project, from scratch', 299, 'Build a small working Python app. We cover variables, functions, and debugging at your pace.'),
            ('sara', 'Graphic Design', 'Design a poster you’ll be proud to share', 249, 'Learn visual hierarchy, typography, and colour through one focused poster project.'),
            ('meera', 'Guitar', 'Your first four chords. Your first song.', 199, 'A relaxed beginner session covering how to hold your guitar, simple chords, and a strumming pattern.'),
            ('kabir', 'Video Editing', 'Make your first video feel like a story', 349, 'Turn your own footage into a short, polished edit. Learn cutting, pacing, and clear audio.'),
            ('riya', 'Spoken English', 'Speak with confidence, one conversation at a time', 149, 'Practise introductions, everyday conversations, and speaking without overthinking every word.'),
            ('dev', 'UI/UX Design', 'From blank canvas to your first app screen', 399, 'Learn how to plan a simple interface and design one useful, well-structured mobile screen.'),
            ('aisha', 'JavaScript', 'Bring your first webpage to life', 299, 'Make buttons, forms, and small interactions work with beginner-friendly JavaScript.'),
            ('neel', 'Excel', 'Excel formulas that actually save you time', 199, 'Learn lookups, conditional formulas, and tidy data through practical student-friendly examples.'),
            ('tara', 'Public Speaking', 'Deliver your next presentation with confidence', 199, 'Practise a clear introduction, a simple structure, and a confident finish for your next college presentation.')]
        for handle, skill, title, price, desc in lessons:
            if handle in students:
                Listing.objects.get_or_create(teacher=students[handle], title=title, defaults={
                    'skill': Skill.objects.get(name=skill), 'description': desc, 'price': price, 'duration': 60})
        self.stdout.write(self.style.SUCCESS('Sample profiles and lessons ready. All sample profiles are labelled.'))
        if options['with_logins']:
            self.stdout.write('LOCAL demo: demo_arjun / LearnTogether!2026 and demo_sara / LearnTogether!2026')
