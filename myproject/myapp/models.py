from django.db import models

class Student(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    dob = models.DateField(null=True, blank=True)
    college = models.CharField(max_length=200)
    branch = models.CharField(max_length=100)  # e.g., CSE, Mechanical, Civil, AI/DS, etc.
    year = models.CharField(max_length=20)     # e.g., 1st, 2nd, 3rd, 4th
    field = models.CharField(max_length=50)    # e.g., Tech, Marketing, Design, etc.
    skills = models.TextField()
    photo = models.ImageField(upload_to='student_photos/', null=True, blank=True)
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)
    id_proof = models.FileField(upload_to='id_proofs/', null=True, blank=True)
    portfolio = models.FileField(upload_to='portfolios/', null=True, blank=True)
    password = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email})"

    @property
    def photo_url(self):
        if self.photo and hasattr(self.photo, 'url'):
            return self.photo.url
        return '/static/myapp/profile1.jpeg'


class Company(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    website = models.URLField(blank=True, null=True)
    industry = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    registration_doc = models.FileField(upload_to='company_docs/', null=True, blank=True)
    password = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.industry})"

    @property
    def logo_url(self):
        if self.logo and hasattr(self.logo, 'url'):
            return self.logo.url
        return '/static/myapp/logo.jpeg'


class SkillNote(models.Model):
    """Admin-managed library of skill study notes & YouTube video course links"""
    skill_name = models.CharField(max_length=100, unique=True)
    notes_url = models.URLField()
    video_url = models.URLField(blank=True, null=True) # Direct YouTube course link
    domain = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.skill_name} (Notes: {self.notes_url} | Video: {self.video_url})"


class Internship(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='internships', null=True, blank=True)
    company_name_override = models.CharField(max_length=150, blank=True, null=True)
    title = models.CharField(max_length=200)
    domain = models.CharField(max_length=50)   # Tech, Marketing, Design, Non-Tech, etc.
    skills = models.TextField()
    courses = models.TextField(blank=True, null=True) # Free Notes Link
    video_url = models.URLField(blank=True, null=True) # YouTube Video Course Link
    duration = models.CharField(max_length=50)
    stipend = models.CharField(max_length=50)
    location = models.CharField(max_length=100, default='Remote')
    seats = models.IntegerField(default=10)
    eligible_batches = models.CharField(max_length=150, default='All Batches', blank=True, null=True) # e.g. 2024, 2025, 2026, 2027, 2028, All Batches
    apply_link = models.URLField(blank=True, null=True) # Optional external apply URL
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_approved = models.BooleanField(default=False) # Admin approval flag
    status = models.CharField(max_length=20, default='Pending') # Pending, Approved, Rejected
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.display_company_name} ({self.status})"

    @property
    def display_company_name(self):
        if self.company:
            return self.company.name
        return self.company_name_override or "Partner Company"

    @property
    def display_company_logo(self):
        if self.company and self.company.logo:
            return self.company.logo.url
        return '/static/myapp/logo.jpeg'

    @property
    def free_notes_url(self):
        if self.courses and self.courses.strip():
            return self.courses.strip()
        return f"https://www.google.com/search?q={self.skills}+interview+questions+notes"

    @property
    def free_video_url(self):
        if self.video_url and self.video_url.strip():
            return self.video_url.strip()
        return f"https://www.youtube.com/results?search_query={self.skills}+full+course+playlist"


class Application(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='applications')
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=30, default='Applied') # Applied, Shortlisted, Selected, Rejected
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'internship')

    def __str__(self):
        return f"{self.student.name} -> {self.internship.title} ({self.status})"
