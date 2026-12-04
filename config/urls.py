from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from skills import views as v

urlpatterns = [path('', v.home, name='home'), path('about/', v.about, name='about'), path('health/', v.health),
    path('join/', v.register, name='register'), path('login/', v.login, name='login'), path('logout/', v.logout, name='logout'),
    path('dashboard/', v.dashboard, name='dashboard'), path('discover/', v.discover, name='discover'),
    path('marketplace/', v.marketplace, name='marketplace'), path('students/<int:pk>/', v.student, name='student'),
    path('profile/', v.profile_edit, name='profile_edit'), path('profile/skills/', v.add_skill, name='add_skill'),
    path('profile/skills/<int:pk>/remove/', v.remove_skill, name='remove_skill'),
    path('lessons/new/', v.listing_edit, name='listing_new'), path('lessons/<int:pk>/edit/', v.listing_edit, name='listing_edit'),
    path('students/<int:pk>/swap/', v.swap_request, name='swap_request'), path('lessons/<int:pk>/book/', v.paid_request, name='paid_request'),
    path('requests/', v.requests, name='requests'), path('requests/<int:pk>/', v.booking, name='booking'),
    path('sessions/', v.sessions, name='sessions'), path('sessions/<int:pk>/calendar/', v.calendar, name='calendar'),
    path('earnings/', v.earnings, name='earnings'), path('notifications/', v.notifications, name='notifications'),
    path('students/<int:pk>/safety/', v.safety_action, name='safety'), path('manage/', v.admin_dashboard, name='admin_dashboard'),
    path('admin/', admin.site.urls),
    path('password-reset/', auth.PasswordResetView.as_view(template_name='password_reset.html', email_template_name='registration/reset_email.txt'), name='password_reset'),
    path('password-reset/sent/', auth.PasswordResetDoneView.as_view(template_name='reset_sent.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth.PasswordResetConfirmView.as_view(template_name='password_reset.html'), name='password_reset_confirm'),
    path('reset/complete/', auth.PasswordResetCompleteView.as_view(template_name='reset_complete.html'), name='password_reset_complete')]
