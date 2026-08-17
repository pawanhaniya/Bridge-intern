from django.db import models
from django.conf import settings
from cloudinary_storage.storage import RawMediaCloudinaryStorage


def get_raw_storage():
    if getattr(settings, 'CLOUDINARY_CLOUD_NAME', ''):
        return RawMediaCloudinaryStorage()
    return None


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
    resume = models.FileField(upload_to='resumes/', storage=get_raw_storage, null=True, blank=True)
    id_proof = models.FileField(upload_to='id_proofs/', storage=get_raw_storage, null=True, blank=True)
    portfolio = models.FileField(upload_to='portfolios/', storage=get_raw_storage, null=True, blank=True)
    password = models.CharField(max_length=255)
    last_activity = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email})"

    @property
    def is_online(self):
        if not self.last_activity:
            return False
        from django.utils import timezone
        from datetime import timedelta
        return (timezone.now() - self.last_activity) < timedelta(minutes=5)

    @property
    def photo_url(self):
        try:
            if self.photo and hasattr(self.photo, 'url') and self.photo.url:
                return self.photo.url
        except Exception:
            pass
        return '/static/myapp/profile1.jpeg'

    @property
    def resume_url(self):
        try:
            if self.resume and hasattr(self.resume, 'url') and self.resume.url:
                return self.resume.url
        except Exception:
            pass
        return None


class Company(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    website = models.URLField(blank=True, null=True)
    industry = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    registration_doc = models.FileField(upload_to='company_docs/', storage=get_raw_storage, null=True, blank=True)
    recruiter_work_id = models.FileField(upload_to='company_work_ids/', storage=get_raw_storage, null=True, blank=True, help_text="Recruiter / HR Work ID Proof")
    authorization_letter = models.FileField(upload_to='company_auth_letters/', storage=get_raw_storage, null=True, blank=True, help_text="Official Authorization / Adhikar Letter")
    is_verified = models.BooleanField(default=False, help_text="Approved by Super Admin")
    password = models.CharField(max_length=255)
    last_activity = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.industry})"

    @property
    def is_online(self):
        if not self.last_activity:
            return False
        from django.utils import timezone
        from datetime import timedelta
        return (timezone.now() - self.last_activity) < timedelta(minutes=5)

    @property
    def logo_url(self):
        try:
            if self.logo and hasattr(self.logo, 'url') and self.logo.url:
                return self.logo.url
        except Exception:
            pass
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


import re


def parse_skills_tokens(skills_text):
    """Split comma/semicolon/pipe/newline separated skills string into individual skill names"""
    if not skills_text:
        return []
    parts = re.split(r'[,;|\n]+', str(skills_text))
    cleaned = []
    for p in parts:
        p_clean = p.strip()
        if p_clean and len(p_clean) >= 2:
            cleaned.append(p_clean)
    return cleaned


def match_skill_resource(skill_term, all_notes=None):
    """Match a single skill keyword to SkillNote library or return fallback search URLs"""
    if all_notes is None:
        all_notes = list(SkillNote.objects.all())
    
    skill_lower = skill_term.lower().strip()
    
    # 1. Exact match
    for note in all_notes:
        if note.skill_name.lower().strip() == skill_lower:
            return {
                'name': skill_term,
                'skill_name': note.skill_name,
                'notes_url': note.notes_url if (note.notes_url and note.notes_url.strip()) else f"https://www.google.com/search?q={skill_term}+notes+tutorial",
                'video_url': note.video_url if (note.video_url and note.video_url.strip()) else f"https://www.youtube.com/results?search_query={skill_term}+course+playlist",
                'has_notes': bool(note.notes_url and note.notes_url.strip()),
                'has_video': bool(note.video_url and note.video_url.strip()),
                'is_in_library': True,
                'note_id': note.id
            }
    
    # 2. Substring match
    for note in all_notes:
        note_name_lower = note.skill_name.lower().strip()
        if skill_lower in note_name_lower or note_name_lower in skill_lower:
            return {
                'name': skill_term,
                'skill_name': note.skill_name,
                'notes_url': note.notes_url if (note.notes_url and note.notes_url.strip()) else f"https://www.google.com/search?q={skill_term}+notes+tutorial",
                'video_url': note.video_url if (note.video_url and note.video_url.strip()) else f"https://www.youtube.com/results?search_query={skill_term}+course+playlist",
                'has_notes': bool(note.notes_url and note.notes_url.strip()),
                'has_video': bool(note.video_url and note.video_url.strip()),
                'is_in_library': True,
                'note_id': note.id
            }

    # 3. Word-level match (e.g. "React" in "React basics", "Photoshop" in "Adobe Photoshop")
    skill_words = set(re.findall(r'\b[a-zA-Z0-9#+]{2,}\b', skill_lower))
    for note in all_notes:
        note_words = set(re.findall(r'\b[a-zA-Z0-9#+]{2,}\b', note.skill_name.lower()))
        common_words = skill_words.intersection(note_words)
        common_words = {w for w in common_words if w not in {'and', 'the', 'for', 'with', 'basics', 'advanced', 'dev', 'developer'}}
        if common_words:
            return {
                'name': skill_term,
                'skill_name': note.skill_name,
                'notes_url': note.notes_url if (note.notes_url and note.notes_url.strip()) else f"https://www.google.com/search?q={skill_term}+notes+tutorial",
                'video_url': note.video_url if (note.video_url and note.video_url.strip()) else f"https://www.youtube.com/results?search_query={skill_term}+course+playlist",
                'has_notes': bool(note.notes_url and note.notes_url.strip()),
                'has_video': bool(note.video_url and note.video_url.strip()),
                'is_in_library': True,
                'note_id': note.id
            }

    # Fallback if not registered in library
    return {
        'name': skill_term,
        'skill_name': skill_term,
        'notes_url': f"https://www.google.com/search?q={skill_term}+study+notes+interview+questions",
        'video_url': f"https://www.youtube.com/results?search_query={skill_term}+full+course+tutorial",
        'has_notes': False,
        'has_video': False,
        'is_in_library': False,
        'note_id': None
    }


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
        try:
            if self.company and self.company.logo and hasattr(self.company.logo, 'url') and self.company.logo.url:
                return self.company.logo.url
        except Exception:
            pass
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

    @property
    def skill_resources_list(self):
        """Returns a list of dicts with individual notes & video URLs for every skill in this internship"""
        tokens = parse_skills_tokens(self.skills)
        if not tokens:
            return []
        all_notes = list(SkillNote.objects.all())
        return [match_skill_resource(t, all_notes) for t in tokens]


class Application(models.Model):
    STATUS_CHOICES = (
        ('Applied', 'Applied'),
        ('Under Review', 'Under Review'),
        ('Selected for Next Round', 'Selected for Next Round / Interview'),
        ('Waitlisted / Comparing', 'Waitlisted / Comparing (Comparing with new candidates)'),
        ('Selected', 'Selected / Offered'),
        ('Rejected', 'Rejected'),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='applications')
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=60, default='Applied', choices=STATUS_CHOICES)
    company_note = models.TextField(blank=True, null=True, help_text="Note/Feedback or Interview Details from Company")
    applied_at = models.DateTimeField(auto_now_add=True)
    status_updated_at = models.DateTimeField(auto_now=True)
    is_read_by_student = models.BooleanField(default=True)

    class Meta:
        unique_together = ('student', 'internship')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.student.name} -> {self.internship.title} ({self.status})"

    @property
    def status_style(self):
        s = (self.status or '').strip().lower()
        if 'select' in s and 'next' not in s and 'round' not in s and 'interview' not in s:
            return {'bg': '#dcfce7', 'color': '#15803d', 'border': '#86efac', 'icon': '🎉', 'label': 'Selected / Offered'}
        elif 'next round' in s or 'interview' in s:
            return {'bg': '#ede9fe', 'color': '#6d28d9', 'border': '#c4b5fd', 'icon': '🎯', 'label': 'Selected for Next Round / Interview'}
        elif 'waitlist' in s or 'compar' in s:
            return {'bg': '#e0f2fe', 'color': '#0369a1', 'border': '#bae6fd', 'icon': '⚖️', 'label': 'Waitlisted (Comparing with New Candidates)'}
        elif 'review' in s:
            return {'bg': '#fef3c7', 'color': '#b45309', 'border': '#fde68a', 'icon': '⏳', 'label': 'Under Review'}
        elif 'reject' in s:
            return {'bg': '#fee2e2', 'color': '#b91c1c', 'border': '#fca5a5', 'icon': '❌', 'label': 'Rejected'}
        else:
            return {'bg': '#f1f5f9', 'color': '#475569', 'border': '#cbd5e1', 'icon': '📝', 'label': 'Applied'}

    @property
    def unread_chat_count_for_student(self):
        return self.chat_messages.filter(sender_type='company', is_read=False).count()

    @property
    def unread_chat_count_for_company(self):
        return self.chat_messages.filter(sender_type='student', is_read=False).count()


class ChatMessage(models.Model):
    SENDER_CHOICES = (
        ('student', 'Student'),
        ('company', 'Company'),
    )

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='chat_messages')
    sender_type = models.CharField(max_length=10, choices=SENDER_CHOICES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.sender_type.upper()}] App #{self.application_id}: {self.message[:30]}"


class TPOffice(models.Model):
    """Training & Placement Officer / College Placement Cell"""
    user_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    college_name = models.CharField(max_length=250)
    designation = models.CharField(max_length=150, default='Head - Training & Placement')
    unique_code = models.CharField(max_length=50, unique=True, db_index=True)
    has_multiple_campuses = models.BooleanField(default=False)
    campuses_list = models.TextField(blank=True, null=True, help_text="Comma-separated campus names e.g. Main Campus, North Campus")
    principal_name = models.CharField(max_length=150, blank=True, null=True)
    principal_email = models.EmailField(blank=True, null=True)
    principal_phone = models.CharField(max_length=20, blank=True, null=True)
    work_id_proof = models.FileField(upload_to='tpo_work_ids/', storage=get_raw_storage, null=True, blank=True)
    college_letter_proof = models.FileField(upload_to='tpo_college_letters/', storage=get_raw_storage, null=True, blank=True)
    tpo_photo = models.ImageField(upload_to='tpo_photos/', null=True, blank=True)
    transfer_order_doc = models.FileField(upload_to='tpo_transfer_orders/', storage=get_raw_storage, null=True, blank=True, help_text="Official TPO Change / Transfer Order Document")
    previous_officer_name = models.CharField(max_length=150, blank=True, null=True)
    previous_officer_email = models.EmailField(blank=True, null=True)
    previous_officer_phone = models.CharField(max_length=20, blank=True, null=True)
    last_handover_at = models.DateTimeField(null=True, blank=True)
    custom_batches = models.TextField(blank=True, null=True, default='2024, 2025, 2026, 2027, 2028', help_text="Comma-separated custom passout batches")
    custom_branches = models.TextField(blank=True, null=True, default='CSE, IT, Mechanical, Civil, Electrical, ECE, AI/DS', help_text="Comma-separated custom branches")
    is_verified = models.BooleanField(default=False, help_text="Approved by Super Admin")
    password = models.CharField(max_length=255)
    last_activity = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user_name} ({self.college_name} - {self.unique_code})"

    @property
    def photo_url(self):
        try:
            if self.tpo_photo and hasattr(self.tpo_photo, 'url') and self.tpo_photo.url:
                return self.tpo_photo.url
        except Exception:
            pass
        return '/static/myapp/profile1.jpeg'

    @property
    def is_online(self):
        if not self.last_activity:
            return False
        from django.utils import timezone
        from datetime import timedelta
        return (timezone.now() - self.last_activity) < timedelta(minutes=5)

    @property
    def campuses(self):
        if not self.has_multiple_campuses or not self.campuses_list:
            return ["Main Campus"]
        c_list = [c.strip() for c in re.split(r'[,;\n]+', self.campuses_list) if c.strip()]
        return c_list if c_list else ["Main Campus"]

    @property
    def batches(self):
        default_set = {'2024', '2025', '2026', '2027', '2028'}
        if self.custom_batches:
            custom_list = [b.strip() for b in re.split(r'[,;\n]+', self.custom_batches) if b.strip()]
            default_set.update(custom_list)
        # Include batches from connected students
        student_batches = set(self.student_connections.filter(status='Approved').values_list('passout_batch', flat=True))
        default_set.update([b.strip() for b in student_batches if b and b.strip()])
        return sorted(list(default_set), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x))

    @property
    def branches(self):
        default_set = {'CSE', 'IT', 'Mechanical', 'Civil', 'Electrical', 'ECE', 'AI/DS'}
        if self.custom_branches:
            custom_list = [b.strip() for b in re.split(r'[,;\n]+', self.custom_branches) if b.strip()]
            default_set.update(custom_list)
        # Include branches from connected students
        student_branches = set(self.student_connections.filter(status='Approved').values_list('branch', flat=True))
        default_set.update([b.strip() for b in student_branches if b and b.strip()])
        return sorted(list(default_set))


class StudentTPOConnection(models.Model):
    """Student to College T&P Officer Connection Request & Verification Mapping"""
    STATUS_CHOICES = (
        ('Pending', 'Pending Approval'),
        ('Approved', 'Approved / Connected'),
        ('Rejected', 'Rejected'),
    )
    tpo = models.ForeignKey(TPOffice, on_delete=models.CASCADE, related_name='student_connections')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='tpo_connections')
    roll_no = models.CharField(max_length=50, help_text="Roll No or Scholar No")
    passout_batch = models.CharField(max_length=20, help_text="e.g. 2025, 2026, 2027")
    branch = models.CharField(max_length=100, help_text="e.g. CSE, IT, Mechanical")
    campus_name = models.CharField(max_length=150, default='Main Campus')
    college_id_card = models.FileField(upload_to='student_college_ids/', storage=get_raw_storage, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    rejection_reason = models.TextField(blank=True, null=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('tpo', 'student')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.student.name} ({self.roll_no}) -> {self.tpo.college_name} [{self.status}]"


class DirectMessage(models.Model):
    """3-Way Direct Communication: TPO <-> Student, TPO <-> Company, Student <-> Company"""
    SENDER_TYPES = (
        ('tpo', 'T&P Officer'),
        ('student', 'Student'),
        ('company', 'Company'),
        ('admin', 'Admin'),
    )
    sender_type = models.CharField(max_length=15, choices=SENDER_TYPES)
    sender_id = models.IntegerField()
    sender_name = models.CharField(max_length=150, blank=True, null=True)
    
    recipient_type = models.CharField(max_length=15, choices=SENDER_TYPES)
    recipient_id = models.IntegerField()
    recipient_name = models.CharField(max_length=150, blank=True, null=True)
    
    subject = models.CharField(max_length=250, default='Placement & Internship Inquiry')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.sender_type} #{self.sender_id}] -> [{self.recipient_type} #{self.recipient_id}]: {self.subject}"


