from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Skill, SkillEntry, Listing, Booking, Session, Feedback, Message, Notification, Block, Report

@admin.register(User)
class StudentAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Student profile', {'fields': ('college', 'headline', 'bio', 'language', 'timezone', 'availability', 'is_demo')}),)
    list_display = ('username', 'email', 'college', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'college')

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'teacher', 'skill', 'price', 'active')
    list_filter = ('active', 'skill__category')
    search_fields = ('title', 'teacher__username')

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('reporter', 'subject', 'created_at', 'resolved')
    list_filter = ('resolved',)
    actions = ['mark_resolved']
    @admin.action(description='Mark selected reports resolved')
    def mark_resolved(self, request, queryset):
        queryset.update(resolved=True)

for model in [Skill, SkillEntry, Booking, Session, Feedback, Message, Notification, Block]:
    admin.site.register(model)
admin.site.site_header = 'SkillSwap administration'
admin.site.site_title = 'SkillSwap'
