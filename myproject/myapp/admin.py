from django.contrib import admin
from .models import Student, Company, Internship, Application, SkillNote

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'college', 'branch', 'year', 'field', 'created_at')
    search_fields = ('name', 'email', 'college', 'branch', 'skills')

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'industry', 'phone', 'created_at')
    search_fields = ('name', 'email', 'industry')

@admin.register(SkillNote)
class SkillNoteAdmin(admin.ModelAdmin):
    list_display = ('skill_name', 'notes_url', 'domain', 'created_at')
    search_fields = ('skill_name', 'domain')

@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
    list_display = ('title', 'display_company_name', 'domain', 'stipend', 'is_approved', 'status', 'created_at')
    list_filter = ('is_approved', 'domain', 'status')
    search_fields = ('title', 'skills')

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'internship', 'status', 'applied_at')
    list_filter = ('status', 'applied_at')
