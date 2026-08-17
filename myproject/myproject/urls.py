from django.contrib import admin
from django.urls import path, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from myapp import views 

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('home', views.home, name='home'),
    path('about', views.about, name='about'),
    
    # Student Routes
    path('student_login', views.student_login, name='student_login'),
    path('student_register', views.student_register, name='student_register'),
    path('student_deshboard', views.student_deshboard, name='student_deshboard'),
    path('student_logout', views.student_logout, name='student_logout'),
    path('edit_student_profile', views.edit_student_profile, name='edit_student_profile'),
    path('apply_internship/<int:internship_id>/', views.apply_internship, name='apply_internship'),
    path('mark_notifications_read', views.mark_notifications_read, name='mark_notifications_read'),
    
    # Company Routes
    path('company_login', views.company_login, name='company_login'),
    path('company_register', views.company_register, name='company_register'),
    path('company_portal', views.company_dashboard, name='company_portal'),
    path('company_dashboard', views.company_dashboard, name='company_dashboard'),
    path('post_internship', views.post_internship, name='post_internship'),
    path('update_applicant_status/<int:application_id>/', views.update_applicant_status, name='update_applicant_status'),
    path('company_logout', views.company_logout, name='company_logout'),

    # Real-Time Application Chat Routes
    path('chat/get/<int:application_id>/', views.get_application_messages, name='get_application_messages'),
    path('chat/send/<int:application_id>/', views.send_application_message, name='send_application_message'),
    path('chat/unread_summary', views.get_unread_chat_summary, name='get_unread_chat_summary'),

    # OTP Verification Routes (Email & Mobile)
    path('send_otp', views.send_otp, name='send_otp'),
    path('verify_otp', views.verify_otp, name='verify_otp'),

    # Password Reset & Forgot Password Routes
    path('forgot_password', views.forgot_password, name='forgot_password'),
    path('send_reset_otp', views.send_reset_otp, name='send_reset_otp'),
    path('verify_reset_otp', views.verify_reset_otp, name='verify_reset_otp'),
    path('reset_password_submit', views.reset_password_submit, name='reset_password_submit'),
    path('student_change_password', views.student_change_password, name='student_change_password'),
    path('company_change_password', views.company_change_password, name='company_change_password'),

    # Training & Placement (T&P) Officer / College Portal Routes
    path('tpo_login', views.tpo_login, name='tpo_login'),
    path('tpo_register', views.tpo_register, name='tpo_register'),
    path('tpo_dashboard', views.tpo_dashboard, name='tpo_dashboard'),
    path('tpo_logout', views.tpo_logout, name='tpo_logout'),
    path('tpo_change_password', views.tpo_change_password, name='tpo_change_password'),
    path('tpo_update_profile_photo', views.tpo_update_profile_photo, name='tpo_update_profile_photo'),
    path('tpo_handover_transfer', views.tpo_handover_transfer, name='tpo_handover_transfer'),
    path('api/tpo_batches_branches/<int:tpo_id>/', views.api_tpo_batches_branches, name='api_tpo_batches_branches'),
    path('tpo_approve_student/<int:connection_id>/', views.tpo_approve_student, name='tpo_approve_student'),
    path('tpo_reject_student/<int:connection_id>/', views.tpo_reject_student, name='tpo_reject_student'),
    path('tpo_edit_student/<int:connection_id>/', views.tpo_edit_student, name='tpo_edit_student'),
    path('tpo_add_batch', views.tpo_add_batch, name='tpo_add_batch'),
    path('tpo_delete_batch/<path:batch_name>/', views.tpo_delete_batch, name='tpo_delete_batch'),
    path('tpo_add_branch', views.tpo_add_branch, name='tpo_add_branch'),
    path('tpo_delete_branch/<path:branch_name>/', views.tpo_delete_branch, name='tpo_delete_branch'),
    path('tpo_broadcast_message', views.tpo_broadcast_message, name='tpo_broadcast_message'),
    path('student_connect_tpo', views.student_connect_tpo, name='student_connect_tpo'),
    path('send_portal_message', views.send_portal_message, name='send_portal_message'),

    # Admin Portal Routes (Fixed Credentials: ps8824039149@gmail.com / pawanlovesuman@03)
    path('admin_login', views.admin_login, name='admin_login'),
    path('admin_logout', views.admin_logout, name='admin_logout'),
    path('admin_portal', views.admin_portal, name='admin_portal'),
    path('admin_approve_tpo/<int:tpo_id>/', views.admin_approve_tpo, name='admin_approve_tpo'),
    path('admin_reject_tpo/<int:tpo_id>/', views.admin_reject_tpo, name='admin_reject_tpo'),
    path('admin_approve_company/<int:company_id>/', views.admin_approve_company, name='admin_approve_company'),
    path('admin_reject_company/<int:company_id>/', views.admin_reject_company, name='admin_reject_company'),
    path('admin_post_internship', views.admin_post_internship, name='admin_post_internship'),
    path('admin_approve_internship/<int:internship_id>/', views.admin_approve_internship, name='admin_approve_internship'),
    path('admin_reject_internship/<int:internship_id>/', views.admin_reject_internship, name='admin_reject_internship'),
    path('admin_delete_internship/<int:internship_id>/', views.admin_delete_internship, name='admin_delete_internship'),
    path('admin_update_internship_notes/<int:internship_id>/', views.admin_update_internship_notes, name='admin_update_internship_notes'),
    path('admin_add_skill_note', views.admin_add_skill_note, name='admin_add_skill_note'),
    path('admin_delete_skill_note/<int:note_id>/', views.admin_delete_skill_note, name='admin_delete_skill_note'),
    path('admin_sync_all_notes', views.admin_sync_all_notes, name='admin_sync_all_notes'),

    # Media files serving (works in both DEBUG=True and DEBUG=False)
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
