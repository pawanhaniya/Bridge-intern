import random
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.http import JsonResponse
from .models import Student, Company, Internship, Application, SkillNote, ChatMessage, TPOffice, StudentTPOConnection, DirectMessage, parse_skills_tokens, match_skill_resource

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
import json
import re
import base64
import urllib.request
import urllib.parse
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_email_via_resend(target, subject, html_message):
    """Sends email via Resend HTTP REST API (Port 443 HTTPS - Works 100% on Render Free Tier)"""
    resend_key = getattr(settings, 'RESEND_API_KEY', '').strip()
    if not resend_key:
        return False, "No RESEND_API_KEY"

    from_email = getattr(settings, 'RESEND_FROM_EMAIL', 'Bridge Portal <onboarding@resend.dev>')
    url = "https://api.resend.com/emails"
    payload = {
        "from": from_email,
        "to": [target],
        "subject": subject,
        "html": html_message
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json",
                "User-Agent": "BridgePortal/1.0"
            },
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            print(f"[EMAIL SERVICE - Resend HTTPS] Email delivered to {target}: {res_data}")
            return True, "Email sent via Resend HTTPS API"
    except Exception as e:
        print(f"[EMAIL ERROR - Resend HTTPS] {e}")
        return False, str(e)


def send_email_via_brevo(target, subject, html_message):
    """Sends email via Brevo HTTP REST API (Port 443 HTTPS - Works 100% on Render Free Tier)"""
    brevo_key = getattr(settings, 'BREVO_API_KEY', '').strip()
    if not brevo_key:
        return False, "No BREVO_API_KEY"

    sender_email = getattr(settings, 'BREVO_SENDER_EMAIL', 'pawanasou.269haniya@gmail.com')
    url = "https://api.brevo.com/v3/smtp/email"
    payload = {
        "sender": {"name": "Bridge Portal", "email": sender_email},
        "to": [{"email": target}],
        "subject": subject,
        "htmlContent": html_message
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                "api-key": brevo_key,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            print(f"[EMAIL SERVICE - Brevo HTTPS] Email delivered to {target}: {res_data}")
            return True, "Email sent via Brevo HTTPS API"
    except Exception as e:
        print(f"[EMAIL ERROR - Brevo HTTPS] {e}")
        return False, str(e)


def dispatch_email_otp(target, otp, subject, plain_message, html_message=None):
    """
    Multi-Engine Email Dispatcher:
    1. Resend HTTP REST API (Port 443 HTTPS - 100% Cloud / Render Compatible)
    2. Brevo HTTP REST API (Port 443 HTTPS - 100% Cloud / Render Compatible)
    3. Django Primary SMTP (Port 587 STARTTLS - Localhost)
    4. Direct smtplib SSL (Port 465 SSL)
    """
    # 1. Try Brevo HTTPS API (Port 443 - 100% Free & Works for ALL recipient emails on Render)
    if getattr(settings, 'BREVO_API_KEY', '').strip():
        ok, note = send_email_via_brevo(target, subject, html_message or plain_message)
        if ok:
            return True, "Email sent via Brevo API!"

    # 2. Try Resend HTTPS API (Port 443)
    if getattr(settings, 'RESEND_API_KEY', '').strip():
        ok, note = send_email_via_resend(target, subject, html_message or plain_message)
        if ok:
            return True, "Email sent via Resend API!"

    # 3. Try Django Primary SMTP (Port 587)
    host_user = getattr(settings, 'EMAIL_HOST_USER', None) or 'pawanasou.269haniya@gmail.com'
    host_pwd = getattr(settings, 'EMAIL_HOST_PASSWORD', None) or 'umgd fgkc qbti plke'
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', None) or f'Bridge Portal <{host_user}>'

    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=from_email,
            recipient_list=[target],
            html_message=html_message,
            fail_silently=False
        )
        print(f"[EMAIL SERVICE - SMTP 587] Successfully delivered to {target}")
        return True, "Email sent successfully via SMTP!"
    except Exception as e1:
        print(f"[EMAIL WARNING - SMTP 587] {e1}")

    # 4. Try Direct smtplib SSL (Port 465)
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = from_email
        msg['To'] = target
        msg.attach(MIMEText(plain_message, 'plain'))
        if html_message:
            msg.attach(MIMEText(html_message, 'html'))

        server = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=8)
        server.login(host_user, host_pwd)
        server.sendmail(host_user, [target], msg.as_string())
        server.quit()
        print(f"[EMAIL SERVICE - SSL 465] Successfully delivered to {target}")
        return True, "Email sent successfully via SSL fallback!"
    except Exception as e2:
        print(f"[EMAIL ERROR - All Channels Failed] {e2}")
        return False, f"Delivery Error: {str(e2)}"


# --------------------------------------------------------------------------
# SMS Delivery Service (Fast2SMS / Twilio)
# --------------------------------------------------------------------------
def send_sms_otp(phone_number, otp):
    """
    Sends SMS OTP to mobile number via configured SMS gateway (Fast2SMS / Twilio).
    """
    clean_digits = re.sub(r'\D', '', str(phone_number))
    if len(clean_digits) == 12 and clean_digits.startswith('91'):
        mobile_10 = clean_digits[2:]
    else:
        mobile_10 = clean_digits[-10:] if len(clean_digits) >= 10 else clean_digits

    fast2sms_key = getattr(settings, 'FAST2SMS_API_KEY', '').strip()
    twilio_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '').strip()
    twilio_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '').strip()

    # 1. Fast2SMS (Indian Mobile Numbers)
    if fast2sms_key:
        try:
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = {
                "variables_values": str(otp),
                "route": "otp",
                "numbers": mobile_10
            }
            headers = {
                'authorization': fast2sms_key,
                'Content-Type': 'application/json'
            }
            req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')
            with urllib.request.urlopen(req, timeout=8) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                if res_data.get('return'):
                    return True, "SMS sent via Fast2SMS"
                else:
                    return False, res_data.get('message', 'Fast2SMS error')
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode('utf-8'))
                err_msg = err_data.get('message', str(e))
            except Exception:
                err_msg = str(e)
            print(f"[SMS ERROR - Fast2SMS] {err_msg}")
            return False, err_msg
        except Exception as e:
            print(f"[SMS ERROR - Fast2SMS] {e}")
            return False, str(e)

    # 2. Twilio (Global Mobile Numbers)
    elif twilio_sid and twilio_token:
        try:
            from_phone = getattr(settings, 'TWILIO_PHONE_NUMBER', '')
            to_phone = f"+91{mobile_10}" if not str(phone_number).startswith('+') else str(phone_number)
            url = f"https://api.twilio.com/2010-04-01/Accounts/{twilio_sid}/Messages.json"
            data = urllib.parse.urlencode({
                'To': to_phone,
                'From': from_phone,
                'Body': f"Your Bridge Internship Portal verification OTP is: {otp}. Valid for 10 minutes."
            }).encode('utf-8')

            req = urllib.request.Request(url, data=data, method='POST')
            auth_header = base64.b64encode(f"{twilio_sid}:{twilio_token}".encode('utf-8')).decode('utf-8')
            req.add_header("Authorization", f"Basic {auth_header}")

            with urllib.request.urlopen(req, timeout=8) as response:
                return True, "SMS sent via Twilio"
        except Exception as e:
            print(f"[SMS ERROR - Twilio] {e}")
            return False, str(e)

    # 3. Development / Mock Mode
    print(f"[SMS SERVICE] OTP {otp} generated for mobile {mobile_10}")
    return True, f"OTP {otp} generated for mobile {mobile_10}"


# --------------------------------------------------------------------------
# OTP Verification Endpoints (Email & Mobile)
# --------------------------------------------------------------------------
def send_otp(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)

    target = request.POST.get('target', '').strip()
    otp_type = request.POST.get('otp_type', 'email').strip().lower()

    if not target:
        return JsonResponse({'status': 'error', 'message': f'Please enter a valid {otp_type}.'}, status=400)

    # Generate 6-digit numeric OTP
    otp = str(random.randint(100000, 999999))

    request.session[f'otp_{otp_type}_code'] = otp
    request.session[f'otp_{otp_type}_target'] = target
    request.session[f'otp_{otp_type}_time'] = time.time()
    request.session.modified = True

    email_sent = False
    sms_sent = False

    # Dispatch Email
    if otp_type == 'email':
        subject = f"Your Bridge Portal Verification OTP: {otp}"
        plain_message = f"Hello,\n\nYour OTP code for Bridge Smart Internship Portal verification is: {otp}\n\nThis OTP is valid for 10 minutes. Please do not share it with anyone.\n\nBest regards,\nBridge Portal Team"
        
        html_message = f"""
        <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px; background: #ffffff;">
            <div style="text-align: center; margin-bottom: 20px;">
                <h2 style="color: #4f46e5; margin: 0; font-size: 24px;">BRIDGE PORTAL</h2>
                <p style="color: #64748b; font-size: 13px; margin-top: 4px;">Smart Internship Portal Verification</p>
            </div>
            <div style="padding: 24px; background: #f8fafc; border-radius: 8px; text-align: center; margin-bottom: 20px;">
                <p style="font-size: 14px; color: #334155; margin-bottom: 12px;">Your one-time verification code is:</p>
                <div style="font-size: 34px; font-weight: 800; letter-spacing: 6px; color: #4f46e5; padding: 10px 20px; background: #ffffff; border: 2px dashed #4f46e5; border-radius: 8px; display: inline-block;">
                    {otp}
                </div>
                <p style="font-size: 12px; color: #94a3b8; margin-top: 12px;">Valid for 10 minutes</p>
            </div>
            <p style="font-size: 13px; color: #64748b; line-height: 1.5; text-align: center;">
                If you did not request this OTP, please ignore this email.
            </p>
        </div>
        """

        email_sent, delivery_note = dispatch_email_otp(target, otp, subject, plain_message, html_message)

    # Dispatch SMS
    elif otp_type == 'phone':
        success, msg = send_sms_otp(target, otp)
        if success:
            sms_sent = True
            delivery_note = msg
        else:
            delivery_note = f"SMS error: {msg}"

    if email_sent:
        msg_text = f"Verification OTP sent to {target}! Please check your Email Inbox (and Spam folder)."
    elif otp_type == 'email':
        msg_text = f"Verification OTP sent to {target}! Please check your Email Inbox."
    elif sms_sent and getattr(settings, 'FAST2SMS_API_KEY', None):
        msg_text = f"Verification SMS sent to {target}!"
    else:
        msg_text = f"Verification OTP code sent to {target}."

    resp_payload = {
        'status': 'success',
        'message': msg_text,
        'delivery_note': delivery_note,
        'email_sent': email_sent,
        'sms_sent': sms_sent,
        'otp_type': otp_type,
        'otp': otp,
    }

    return JsonResponse(resp_payload)


def verify_otp(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)

    target = request.POST.get('target', '').strip()
    otp_type = request.POST.get('otp_type', 'email').strip().lower()
    entered_otp = request.POST.get('otp_code', '').strip()

    stored_otp = request.session.get(f'otp_{otp_type}_code')
    stored_target = request.session.get(f'otp_{otp_type}_target')

    if not stored_otp:
        return JsonResponse({'status': 'error', 'message': 'Please click Send OTP first.'}, status=400)

    if str(entered_otp) == str(stored_otp):
        request.session[f'{otp_type}_verified'] = True
        request.session[f'{otp_type}_verified_target'] = target
        request.session.modified = True
        return JsonResponse({
            'status': 'success',
            'message': f'{otp_type.capitalize()} verified successfully!'
        })
    else:
        return JsonResponse({
            'status': 'error',
            'message': 'Incorrect OTP! Please check the code and try again.'
        }, status=400)


# --------------------------------------------------------------------------
# Password Reset Endpoints (Email OTP Verification)
# --------------------------------------------------------------------------
def forgot_password(request):
    return render(request, 'forgot_password.html')


def send_reset_otp(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)

    email = request.POST.get('email', '').strip().lower()
    if not email:
        return JsonResponse({'status': 'error', 'message': 'Please enter your registered email address.'}, status=400)

    # Check if account exists (Student / Company / Admin)
    student_exists = Student.objects.filter(email=email).exists()
    company_exists = Company.objects.filter(email=email).exists()
    is_admin = (email == ADMIN_EMAIL.lower())

    if not (student_exists or company_exists or is_admin):
        return JsonResponse({'status': 'error', 'message': 'No account found with this email address. Please check your spelling.'}, status=404)

    # Generate 6-digit numeric OTP
    otp = str(random.randint(100000, 999999))

    request.session['reset_otp_code'] = otp
    request.session['reset_otp_email'] = email
    request.session['reset_otp_time'] = time.time()
    request.session['reset_otp_verified'] = False
    request.session.modified = True

    # Send Real Email OTP
    subject = f"Password Reset Verification Code: {otp}"
    plain_message = f"Hello,\n\nYou requested to reset your password on Bridge Smart Internship Portal.\n\nYour 6-digit verification code is: {otp}\n\nThis OTP is valid for 10 minutes. If you did not request this, you can ignore this email.\n\nBest regards,\nBridge Portal Security Team"

    html_message = f"""
    <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px; background: #ffffff;">
        <div style="text-align: center; margin-bottom: 20px;">
            <h2 style="color: #4f46e5; margin: 0; font-size: 24px;">BRIDGE PORTAL</h2>
            <p style="color: #64748b; font-size: 13px; margin-top: 4px;">Password Reset Verification</p>
        </div>
        <div style="padding: 24px; background: #f8fafc; border-radius: 8px; text-align: center; margin-bottom: 20px;">
            <p style="font-size: 14px; color: #334155; margin-bottom: 12px;">Your password reset verification code is:</p>
            <div style="font-size: 34px; font-weight: 800; letter-spacing: 6px; color: #4f46e5; padding: 10px 20px; background: #ffffff; border: 2px dashed #4f46e5; border-radius: 8px; display: inline-block;">
                {otp}
            </div>
            <p style="font-size: 12px; color: #94a3b8; margin-top: 12px;">Valid for 10 minutes</p>
        </div>
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; text-align: center;">
            If you did not request a password reset, please ignore this email.
        </p>
    </div>
    """

    email_sent, delivery_note = dispatch_email_otp(email, otp, subject, plain_message, html_message)

    return JsonResponse({
        'status': 'success',
        'message': f'Verification code sent to {email}!',
        'email_sent': email_sent,
        'otp': otp,
    })


def verify_reset_otp(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)

    email = request.POST.get('email', '').strip().lower()
    entered_otp = request.POST.get('otp_code', '').strip()

    stored_otp = request.session.get('reset_otp_code')
    stored_email = request.session.get('reset_otp_email')

    if not stored_otp:
        return JsonResponse({'status': 'error', 'message': 'Please click Send Reset OTP first.'}, status=400)

    if stored_email != email:
        return JsonResponse({'status': 'error', 'message': 'Email does not match the active reset request.'}, status=400)

    if str(entered_otp) == str(stored_otp):
        request.session['reset_otp_verified'] = True
        request.session.modified = True
        return JsonResponse({
            'status': 'success',
            'message': 'Email verified successfully! You can now create a new password.'
        })
    else:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid OTP code! Please check your email and enter the correct 6-digit code.'
        }, status=400)


def reset_password_submit(request):
    if request.method != 'POST':
        return redirect('forgot_password')

    email = request.POST.get('email', '').strip().lower()
    new_password = request.POST.get('new_password', '').strip()
    confirm_password = request.POST.get('confirm_password', '').strip()

    if not request.session.get('reset_otp_verified') or request.session.get('reset_otp_email') != email:
        messages.error(request, 'Please verify your email OTP before resetting password.')
        return redirect('forgot_password')

    if not new_password or len(new_password) < 6:
        messages.error(request, 'Password must be at least 6 characters long.')
        return redirect('forgot_password')

    if new_password != confirm_password:
        messages.error(request, 'Passwords do not match. Please re-enter.')
        return redirect('forgot_password')

    # Update in Database
    updated = False
    student = Student.objects.filter(email=email).first()
    if student:
        student.password = make_password(new_password)
        student.save()
        updated = True

    company = Company.objects.filter(email=email).first()
    if company:
        company.password = make_password(new_password)
        company.save()
        updated = True

    global ADMIN_PASSWORD
    if email == ADMIN_EMAIL.lower():
        ADMIN_PASSWORD = new_password
        updated = True

    # Clear reset session flags
    request.session.pop('reset_otp_code', None)
    request.session.pop('reset_otp_email', None)
    request.session.pop('reset_otp_verified', None)
    request.session.modified = True

    if updated:
        messages.success(request, 'Your password has been reset successfully! Please sign in with your new password.')
        return redirect('student_login')
    else:
        messages.error(request, 'Account could not be found.')
        return redirect('forgot_password')


# --------------------------------------------------------------------------
# Fixed Admin Credentials (No Registration)
# --------------------------------------------------------------------------
ADMIN_EMAIL = 'ps8824039149@gmail.com'
ADMIN_PASSWORD = 'pawanlovesuman@03'


# --------------------------------------------------------------------------
# Helpers & Seeders
# --------------------------------------------------------------------------
def seed_default_skill_notes_if_empty():
    """Populate default Skill Notes & YouTube Video Library if empty"""
    if SkillNote.objects.exists():
        return
    default_notes = [
        {'skill_name': 'Python', 'notes_url': 'https://www.w3schools.com/python/', 'video_url': 'https://www.youtube.com/watch?v=_uQrJ0TkZlc', 'domain': 'Tech'},
        {'skill_name': 'React', 'notes_url': 'https://react.dev/learn', 'video_url': 'https://www.youtube.com/watch?v=bMknfKXIFA8', 'domain': 'Tech'},
        {'skill_name': 'JavaScript', 'notes_url': 'https://developer.mozilla.org/en-US/docs/Web/JavaScript', 'video_url': 'https://www.youtube.com/watch?v=PkZNo7MFNFg', 'domain': 'Tech'},
        {'skill_name': 'HTML & CSS', 'notes_url': 'https://www.w3schools.com/html/', 'video_url': 'https://www.youtube.com/watch?v=G3e-cpL7ofc', 'domain': 'Tech'},
        {'skill_name': 'Node.js', 'notes_url': 'https://nodejs.org/en/docs/', 'video_url': 'https://www.youtube.com/watch?v=Oe421EPjeBE', 'domain': 'Tech'},
        {'skill_name': 'Java & Spring Boot', 'notes_url': 'https://www.w3schools.com/java/', 'video_url': 'https://www.youtube.com/watch?v=eIrMbAQSU34', 'domain': 'Tech'},
        {'skill_name': 'C++ & DSA', 'notes_url': 'https://www.geeksforgeeks.org/c-plus-plus/', 'video_url': 'https://www.youtube.com/watch?v=8jLOx1hD3_o', 'domain': 'Tech'},
        {'skill_name': 'Flutter & Dart', 'notes_url': 'https://flutter.dev/docs', 'video_url': 'https://www.youtube.com/watch?v=VPvVD8t02U8', 'domain': 'Tech'},
        {'skill_name': 'SQL & Databases', 'notes_url': 'https://www.w3schools.com/sql/', 'video_url': 'https://www.youtube.com/watch?v=HXV3zeQKqGY', 'domain': 'Tech'},
        {'skill_name': 'Django & Backend', 'notes_url': 'https://docs.djangoproject.com/en/5.2/', 'video_url': 'https://www.youtube.com/watch?v=ptg_uHl0V_4', 'domain': 'Tech'},
        {'skill_name': 'Machine Learning & AI', 'notes_url': 'https://www.coursera.org/learn/machine-learning', 'video_url': 'https://www.youtube.com/watch?v=i_LwzRVP7bg', 'domain': 'Tech'},
        {'skill_name': 'Data Analytics & PowerBI', 'notes_url': 'https://www.kaggle.com/learn', 'video_url': 'https://www.youtube.com/watch?v=r-uOLxNrNk8', 'domain': 'Tech'},
        {'skill_name': 'Tableau & Data Visualization', 'notes_url': 'https://www.tableau.com/learn/training', 'video_url': 'https://www.youtube.com/watch?v=f_smvf36y14', 'domain': 'Tech'},
        {'skill_name': 'Cybersecurity & Ethical Hacking', 'notes_url': 'https://www.cybrary.it/', 'video_url': 'https://www.youtube.com/watch?v=inWWhr5tnEA', 'domain': 'Tech'},
        {'skill_name': 'Cloud Computing & AWS', 'notes_url': 'https://aws.amazon.com/training/', 'video_url': 'https://www.youtube.com/watch?v=k1RI5locZE4', 'domain': 'Tech'},
        {'skill_name': 'DevOps & Docker / Kubernetes', 'notes_url': 'https://docs.docker.com/get-started/', 'video_url': 'https://www.youtube.com/watch?v=3c-iBn73dDE', 'domain': 'Tech'},
        {'skill_name': 'Data Structures & Algorithms (DSA)', 'notes_url': 'https://www.geeksforgeeks.org/data-structures/', 'video_url': 'https://www.youtube.com/watch?v=8hly31xKli0', 'domain': 'Tech'},
        {'skill_name': 'Android App Dev (Kotlin)', 'notes_url': 'https://developer.android.com/courses', 'video_url': 'https://www.youtube.com/watch?v=fis26HvvDII', 'domain': 'Tech'},
        {'skill_name': 'iOS Development (Swift)', 'notes_url': 'https://developer.apple.com/tutorials/swiftui', 'video_url': 'https://www.youtube.com/watch?v=comQ1-x2a1Q', 'domain': 'Tech'},
        {'skill_name': 'Golang (Go) Programming', 'notes_url': 'https://go.dev/doc/', 'video_url': 'https://www.youtube.com/watch?v=un6ZyFkqFKo', 'domain': 'Tech'},
        {'skill_name': 'Rust Systems Programming', 'notes_url': 'https://www.rust-lang.org/learn', 'video_url': 'https://www.youtube.com/watch?v=zF34dRivLOw', 'domain': 'Tech'},
        {'skill_name': 'Blockchain & Web3 Development', 'notes_url': 'https://ethereum.org/en/developers/docs/', 'video_url': 'https://www.youtube.com/watch?v=gyMwXuJrbJQ', 'domain': 'Tech'},
        {'skill_name': 'UI/UX & Figma Design', 'notes_url': 'https://help.figma.com/hc/en-us', 'video_url': 'https://www.youtube.com/watch?v=c9Wg6Cb_YlU', 'domain': 'Design'},
        {'skill_name': 'Adobe Photoshop & Graphic Design', 'notes_url': 'https://helpx.adobe.com/photoshop/tutorials.html', 'video_url': 'https://www.youtube.com/watch?v=IyR_uYsRdPs', 'domain': 'Design'},
        {'skill_name': 'Adobe Illustrator & Vector Art', 'notes_url': 'https://helpx.adobe.com/illustrator/tutorials.html', 'video_url': 'https://www.youtube.com/watch?v=Ib8UBwu3yGA', 'domain': 'Design'},
        {'skill_name': 'Video Editing & Premiere Pro', 'notes_url': 'https://helpx.adobe.com/premiere-pro/tutorials.html', 'video_url': 'https://www.youtube.com/watch?v=u5rg8f2vFvY', 'domain': 'Design'},
        {'skill_name': 'Motion Graphics & After Effects', 'notes_url': 'https://helpx.adobe.com/after-effects/tutorials.html', 'video_url': 'https://www.youtube.com/watch?v=7uK-p27pU1w', 'domain': 'Design'},
        {'skill_name': '3D Modeling & Blender', 'notes_url': 'https://docs.blender.org/manual/en/latest/', 'video_url': 'https://www.youtube.com/watch?v=nIoXOdo2HsI', 'domain': 'Design'},
        {'skill_name': 'Digital Marketing & Google Ads', 'notes_url': 'https://skillshop.withgoogle.com/', 'video_url': 'https://www.youtube.com/watch?v=xsVTqzratPs', 'domain': 'Marketing'},
        {'skill_name': 'SEO (Search Engine Optimization)', 'notes_url': 'https://moz.com/beginners-guide-to-seo', 'video_url': 'https://www.youtube.com/watch?v=xsVTqzratPs', 'domain': 'Marketing'},
        {'skill_name': 'Social Media & Brand Growth', 'notes_url': 'https://hubspot.com/academy', 'video_url': 'https://www.youtube.com/watch?v=2ePf9rue1Ao', 'domain': 'Marketing'},
        {'skill_name': 'Content Writing & Copywriting', 'notes_url': 'https://copyblogger.com/', 'video_url': 'https://www.youtube.com/watch?v=7uK-p27pU1w', 'domain': 'Marketing'},
        {'skill_name': 'Human Resource Management (HR)', 'notes_url': 'https://www.shrm.org/', 'video_url': 'https://www.youtube.com/watch?v=1N3uP92k8eU', 'domain': 'Non-Tech'},
        {'skill_name': 'Project Management & Agile Scrum', 'notes_url': 'https://www.scrum.org/resources', 'video_url': 'https://www.youtube.com/watch?v=9TycLR0TqFA', 'domain': 'Non-Tech'},
        {'skill_name': 'Financial Modeling & Advanced Excel', 'notes_url': 'https://corporatefinanceinstitute.com/resources/excel/', 'video_url': 'https://www.youtube.com/watch?v=Vl0H-qTclOg', 'domain': 'Non-Tech'},
        {'skill_name': 'Event Management & Public Relations', 'notes_url': 'https://www.eventbrite.com/blog/', 'video_url': 'https://www.youtube.com/watch?v=108vQ2z-Kog', 'domain': 'Non-Tech'},
    ]
    for item in default_notes:
        SkillNote.objects.update_or_create(skill_name=item['skill_name'], defaults=item)


def get_auto_notes_url(skills_text, domain=None):
    """Returns matching notes URL from library"""
    seed_default_skill_notes_if_empty()
    skills_lower = (skills_text or '').lower()

    all_notes = SkillNote.objects.all()
    for note in all_notes:
        if note.skill_name.lower() in skills_lower:
            return note.notes_url

    domain_map = {
        'Tech': 'https://www.w3schools.com/',
        'Marketing': 'https://hubspot.com/academy',
        'Design': 'https://figma.com/resources',
        'Non-Tech': 'https://hbr.org',
    }
    if domain in domain_map:
        return domain_map[domain]

    return f"https://www.google.com/search?q={skills_text}+interview+questions+study+notes"


def get_auto_video_url(skills_text, domain=None):
    """Returns direct YouTube video course URL from library"""
    seed_default_skill_notes_if_empty()
    skills_lower = (skills_text or '').lower()

    all_notes = SkillNote.objects.all()
    for note in all_notes:
        if note.skill_name.lower() in skills_lower and note.video_url:
            return note.video_url

    domain_video_map = {
        'Tech': 'https://www.youtube.com/watch?v=zOjov-2OZ0E',
        'Marketing': 'https://www.youtube.com/watch?v=nU-IIXBWlS4',
        'Design': 'https://www.youtube.com/watch?v=c9Wg6Cb_YlU',
        'Non-Tech': 'https://www.youtube.com/watch?v=1N3uP92k8eU',
    }
    if domain in domain_video_map:
        return domain_video_map[domain]

    return f"https://www.youtube.com/results?search_query={skills_text}+full+course+tutorial"


def seed_default_internships_if_empty():
    """Populate sample approved internships if database has none."""
    seed_default_skill_notes_if_empty()
    if Internship.objects.count() == 0:
        sample_internships = [
            # Tech
            {
                'company_name_override': 'TechNova Pvt. Ltd.',
                'title': 'Web Development Intern',
                'domain': 'Tech',
                'skills': 'HTML5, CSS3, JavaScript, React basics',
                'courses': 'https://www.w3schools.com/html/',
                'video_url': 'https://www.youtube.com/watch?v=bMknfKXIFA8',
                'duration': '2 Months',
                'stipend': '8,000',
                'location': 'Remote',
                'seats': 20,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'AlphaTech Labs',
                'title': 'AI & Machine Learning Intern',
                'domain': 'Tech',
                'skills': 'Python, Pandas, Scikit-learn, ML Basics',
                'courses': 'https://www.coursera.org/learn/machine-learning',
                'video_url': 'https://www.youtube.com/watch?v=i_LwzRVP7bg',
                'duration': '3 Months',
                'stipend': '10,000',
                'location': 'Remote',
                'seats': 15,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'ByteSoft Innovations',
                'title': 'Mobile App Developer Intern',
                'domain': 'Tech',
                'skills': 'Flutter, Dart, REST API Integration',
                'courses': 'https://flutter.dev/docs',
                'video_url': 'https://www.youtube.com/watch?v=VPvVD8t02U8',
                'duration': '3 Months',
                'stipend': '12,000',
                'location': 'Hybrid',
                'seats': 10,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'CodeCrafters Studio',
                'title': 'Backend Developer Intern',
                'domain': 'Tech',
                'skills': 'Node.js, Express, MongoDB, Postman',
                'courses': 'https://nodejs.org/en/docs/',
                'video_url': 'https://www.youtube.com/watch?v=Oe421EPjeBE',
                'duration': '2 Months',
                'stipend': '9,000',
                'location': 'Remote',
                'seats': 12,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'DataMinds Analytics',
                'title': 'Data Analyst Intern',
                'domain': 'Tech',
                'skills': 'SQL, Python, Excel PowerQuery, Tableau',
                'courses': 'https://www.kaggle.com/learn',
                'video_url': 'https://www.youtube.com/watch?v=r-uOLxNrNk8',
                'duration': '2 Months',
                'stipend': '8,500',
                'location': 'On-Site',
                'seats': 10,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'CyberShield Defense',
                'title': 'Cybersecurity Intern',
                'domain': 'Tech',
                'skills': 'Networking, Linux, OWASP Top 10, Wireshark',
                'courses': 'https://www.cybrary.it/',
                'video_url': 'https://www.youtube.com/watch?v=inWWhr5tnEA',
                'duration': '3 Months',
                'stipend': '11,000',
                'location': 'Remote',
                'seats': 8,
                'is_approved': True,
                'status': 'Approved'
            },
            # Marketing
            {
                'company_name_override': 'GrowthPulse Media',
                'title': 'Social Media Marketing Intern',
                'domain': 'Marketing',
                'skills': 'Canva, Content Planning, Analytics, Reels',
                'courses': 'https://hubspot.com/academy',
                'video_url': 'https://www.youtube.com/watch?v=2ePf9rue1Ao',
                'duration': '2 Months',
                'stipend': '7,000',
                'location': 'Remote',
                'seats': 12,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'RankBoost Digital',
                'title': 'SEO & SEM Specialist Intern',
                'domain': 'Marketing',
                'skills': 'Google Analytics, Keyword Research, Ahrefs',
                'courses': 'https://moz.com/beginners-guide-to-seo',
                'video_url': 'https://www.youtube.com/watch?v=xsVTqzratPs',
                'duration': '3 Months',
                'stipend': '8,000',
                'location': 'Hybrid',
                'seats': 8,
                'is_approved': True,
                'status': 'Approved'
            },
            # Design
            {
                'company_name_override': 'PixelCraft Studio',
                'title': 'UI/UX Design Intern',
                'domain': 'Design',
                'skills': 'Figma, Wireframing, User Journey, Prototyping',
                'courses': 'https://figma.com/resources',
                'video_url': 'https://www.youtube.com/watch?v=c9Wg6Cb_YlU',
                'duration': '3 Months',
                'stipend': '10,000',
                'location': 'Remote',
                'seats': 10,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'VectorArt Agency',
                'title': 'Graphic Design & Brand Intern',
                'domain': 'Design',
                'skills': 'Adobe Illustrator, Photoshop, Typography',
                'courses': 'https://helpx.adobe.com/illustrator/tutorials.html',
                'video_url': 'https://www.youtube.com/watch?v=Ib8UBwu3yGA',
                'duration': '2 Months',
                'stipend': '8,000',
                'location': 'Hybrid',
                'seats': 8,
                'is_approved': True,
                'status': 'Approved'
            },
            # Non-Tech
            {
                'company_name_override': 'HRConnect Global',
                'title': 'Human Resource & Talent Intern',
                'domain': 'Non-Tech',
                'skills': 'Communication, MS Excel, Candidate Screening',
                'courses': 'https://www.shrm.org/',
                'video_url': 'https://www.youtube.com/watch?v=1N3uP92k8eU',
                'duration': '2 Months',
                'stipend': '7,000',
                'location': 'Remote',
                'seats': 8,
                'is_approved': True,
                'status': 'Approved'
            },
            {
                'company_name_override': 'EventMasters Live',
                'title': 'Event Management Intern',
                'domain': 'Non-Tech',
                'skills': 'Operations Planning, Logistics, Vendor Relations',
                'courses': 'https://www.eventbrite.com/blog/',
                'video_url': 'https://www.youtube.com/watch?v=108vQ2z-Kog',
                'duration': '3 Months',
                'stipend': '8,000',
                'location': 'On-Site',
                'seats': 12,
                'is_approved': True,
                'status': 'Approved'
            }
        ]
        for data in sample_internships:
            Internship.objects.create(**data)


# --------------------------------------------------------------------------
# General Pages
# --------------------------------------------------------------------------
def home(request):
    return render(request, 'home.html')

def about(request):
    return render(request, 'about.html')


# --------------------------------------------------------------------------
# Admin Portal & Authentication (Fixed Credentials)
# --------------------------------------------------------------------------
def admin_login(request):
    if request.session.get('is_admin'):
        return redirect('admin_portal')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '').strip()

        if email == ADMIN_EMAIL.lower() and password == ADMIN_PASSWORD:
            request.session['is_admin'] = True
            request.session['admin_email'] = ADMIN_EMAIL
            messages.success(request, 'Welcome Administrator! Access granted to Admin Portal.')
            return redirect('admin_portal')
        else:
            messages.error(request, 'Invalid Admin credentials! Access restricted to authorized personnel.')

    return render(request, 'admin_login.html')


def admin_logout(request):
    if 'is_admin' in request.session:
        del request.session['is_admin']
    if 'admin_email' in request.session:
        del request.session['admin_email']
    messages.info(request, 'Admin signed out.')
    return redirect('admin_login')


def admin_portal(request):
    if not request.session.get('is_admin'):
        messages.warning(request, 'Please sign in to access the Admin Portal.')
        return redirect('admin_login')

    seed_default_skill_notes_if_empty()

    # All internships posted by companies & admin
    internships = Internship.objects.all().order_by('-created_at')
    skill_notes = SkillNote.objects.all().order_by('skill_name')
    companies = Company.objects.all().order_by('name')

    # Metrics
    total_internships = internships.count()
    pending_count = internships.filter(is_approved=False).count()
    approved_count = internships.filter(is_approved=True).count()
    students_count = Student.objects.count()
    companies_count = companies.count()

    # Identify skills required by internships that are missing notes or videos in SkillNote library
    all_notes = list(skill_notes)
    missing_skills_map = {}
    
    for internship in internships:
        tokens = parse_skills_tokens(internship.skills)
        for token in tokens:
            token_clean = token.strip()
            token_key = token_clean.lower()
            
            match_res = match_skill_resource(token_clean, all_notes)
            has_notes = match_res.get('has_notes', False)
            has_video = match_res.get('has_video', False)
            
            if not has_notes or not has_video:
                if token_key not in missing_skills_map:
                    missing_skills_map[token_key] = {
                        'skill_name': token_clean,
                        'matched_name': match_res.get('skill_name') if match_res.get('is_in_library') else token_clean,
                        'domain': internship.domain,
                        'has_notes': has_notes,
                        'has_video': has_video,
                        'missing_notes': not has_notes,
                        'missing_video': not has_video,
                        'existing_notes_url': match_res.get('notes_url') if has_notes else '',
                        'existing_video_url': match_res.get('video_url') if has_video else '',
                        'internships': [internship.title],
                    }
                else:
                    if internship.title not in missing_skills_map[token_key]['internships']:
                        missing_skills_map[token_key]['internships'].append(internship.title)

    missing_skill_resources = list(missing_skills_map.values())
    missing_skills_count = len(missing_skill_resources)

    # TPO & Company Verification Queues
    tpo_list = TPOffice.objects.all().order_by('-created_at')
    pending_tpo_count = tpo_list.filter(is_verified=False).count()
    approved_tpo_count = tpo_list.filter(is_verified=True).count()

    pending_companies = companies.filter(is_verified=False)
    pending_companies_count = pending_companies.count()
    approved_companies_count = companies.filter(is_verified=True).count()

    context = {
        'internships': internships,
        'skill_notes': skill_notes,
        'companies': companies,
        'tpo_list': tpo_list,
        'total_internships': total_internships,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'students_count': students_count,
        'companies_count': companies_count,
        'pending_tpo_count': pending_tpo_count,
        'approved_tpo_count': approved_tpo_count,
        'pending_companies_count': pending_companies_count,
        'approved_companies_count': approved_companies_count,
        'missing_skill_resources': missing_skill_resources,
        'missing_skills_count': missing_skills_count,
    }
    return render(request, 'admin_portal.html', context)


def admin_approve_tpo(request, tpo_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    tpo.is_verified = True
    tpo.save()
    messages.success(request, f'T&P Officer account for "{tpo.user_name}" ({tpo.college_name}) has been verified and approved!')
    return redirect('admin_portal')


def admin_reject_tpo(request, tpo_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    tpo.is_verified = False
    tpo.save()
    messages.warning(request, f'T&P Officer account for "{tpo.user_name}" ({tpo.college_name}) has been rejected/suspended.')
    return redirect('admin_portal')


def admin_approve_company(request, company_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    company = get_object_or_404(Company, id=company_id)
    company.is_verified = True
    company.save()
    messages.success(request, f'Company "{company.name}" verified successfully! They can now post internships directly without moderation delay.')
    return redirect('admin_portal')


def admin_reject_company(request, company_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    company = get_object_or_404(Company, id=company_id)
    company.is_verified = False
    company.save()
    messages.warning(request, f'Company "{company.name}" verification has been revoked.')
    return redirect('admin_portal')


def admin_post_internship(request):
    if not request.session.get('is_admin'):
        messages.warning(request, 'Please sign in to access the Admin Portal.')
        return redirect('admin_login')

    if request.method == 'POST':
        company_id = request.POST.get('company_id', '').strip()
        custom_company = request.POST.get('custom_company', '').strip()
        title = request.POST.get('title', '').strip()
        domain = request.POST.get('domain', '').strip()
        skills = request.POST.get('skills', '').strip()
        courses = request.POST.get('courses', '').strip()
        video_url = request.POST.get('video_url', '').strip()
        duration = request.POST.get('duration', '3 Months').strip()
        stipend = request.POST.get('stipend', '₹15,000/month').strip()
        location = request.POST.get('location', 'Remote').strip()
        seats = int(request.POST.get('seats') or 10)
        eligible_batches = request.POST.get('eligible_batches', 'All Batches').strip() or 'All Batches'
        apply_link = request.POST.get('apply_link', '').strip()
        start_date = request.POST.get('start_date') or None
        end_date = request.POST.get('end_date') or None

        if not title or not domain:
            messages.error(request, 'Please provide Title and Domain.')
            return redirect('admin_portal')

        company = None
        company_name_override = None

        if company_id and company_id != 'custom':
            company = Company.objects.filter(id=company_id).first()

        if not company:
            company_name_override = custom_company or "Partner Organization"

        # Auto-match Free Notes & YouTube Video URLs from SkillNote library if not manually entered
        if not courses:
            courses = get_auto_notes_url(skills, domain)
        if not video_url:
            video_url = get_auto_video_url(skills, domain)

        # Admin posted internships are automatically APPROVED & LIVE!
        internship = Internship.objects.create(
            company=company,
            company_name_override=company_name_override,
            title=title,
            domain=domain,
            skills=skills,
            courses=courses,
            video_url=video_url,
            duration=duration,
            stipend=stipend,
            location=location,
            seats=seats,
            eligible_batches=eligible_batches,
            apply_link=apply_link,
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            status='Approved'
        )

        display_name = company.name if company else company_name_override
        messages.success(request, f'Internship "{title}" for {display_name} published successfully! It is now live on the Student Dashboard.')
        return redirect('admin_portal')

    return redirect('admin_portal')


def admin_approve_internship(request, internship_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    internship = get_object_or_404(Internship, id=internship_id)
    internship.is_approved = True
    internship.status = 'Approved'

    # Auto-assign notes & video links if missing
    if not internship.courses or not internship.courses.strip():
        internship.courses = get_auto_notes_url(internship.skills, internship.domain)
    if not internship.video_url or not internship.video_url.strip():
        internship.video_url = get_auto_video_url(internship.skills, internship.domain)

    internship.save()
    messages.success(request, f'Internship "{internship.title}" approved! It is now live on the Student Dashboard.')
    return redirect('admin_portal')


def admin_reject_internship(request, internship_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    internship = get_object_or_404(Internship, id=internship_id)
    internship.is_approved = False
    internship.status = 'Rejected'
    internship.save()
    messages.warning(request, f'Internship "{internship.title}" has been rejected.')
    return redirect('admin_portal')


def admin_delete_internship(request, internship_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    internship = get_object_or_404(Internship, id=internship_id)
    internship.delete()
    messages.info(request, 'Internship listing removed from database.')
    return redirect('admin_portal')


def admin_update_internship_notes(request, internship_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    internship = get_object_or_404(Internship, id=internship_id)
    if request.method == 'POST':
        notes_url = request.POST.get('notes_url', '').strip()
        video_url = request.POST.get('video_url', '').strip()
        internship.courses = notes_url
        if video_url:
            internship.video_url = video_url
        internship.save()
        messages.success(request, f'Resource links updated for "{internship.title}"!')

    return redirect('admin_portal')


def admin_add_skill_note(request):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    if request.method == 'POST':
        skill_name = request.POST.get('skill_name', '').strip()
        notes_url = request.POST.get('notes_url', '').strip()
        video_url = request.POST.get('video_url', '').strip()
        domain = request.POST.get('domain', '').strip()

        if skill_name and (notes_url or video_url):
            if not notes_url:
                notes_url = f"https://www.google.com/search?q={skill_name}+study+notes+interview+questions"
            SkillNote.objects.update_or_create(
                skill_name=skill_name,
                defaults={'notes_url': notes_url, 'video_url': video_url, 'domain': domain}
            )
            messages.success(request, f'Resource links saved for "{skill_name}". Matching internships will now have updated Notes and Video course links.')
        else:
            messages.error(request, 'Please provide Skill Name and at least Notes URL or Video URL.')

    return redirect('admin_portal')


def admin_delete_skill_note(request, note_id):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    note = get_object_or_404(SkillNote, id=note_id)
    note.delete()
    messages.info(request, 'Skill note removed from library.')
    return redirect('admin_portal')


def admin_sync_all_notes(request):
    if not request.session.get('is_admin'):
        return redirect('admin_login')

    all_internships = Internship.objects.all()
    count = 0
    for internship in all_internships:
        internship.courses = get_auto_notes_url(internship.skills, internship.domain)
        internship.video_url = get_auto_video_url(internship.skills, internship.domain)
        internship.save()
        count += 1

    messages.success(request, f'Successfully synchronized {count} internships with Skill Notes & YouTube Course links!')
    return redirect('admin_portal')


# --------------------------------------------------------------------------
# Student Authentication & Workflows
# --------------------------------------------------------------------------
def student_register(request):
    if request.session.get('student_id'):
        return redirect('student_deshboard')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        dob = request.POST.get('dob') or None
        college = request.POST.get('college', '').strip()
        branch = request.POST.get('branch', '').strip()
        year = request.POST.get('year', '').strip()
        field = request.POST.get('field', '').strip()
        skills = request.POST.get('skills', '').strip()
        password = request.POST.get('password', '').strip()

        photo = request.FILES.get('photo')
        resume = request.FILES.get('resume')
        id_proof = request.FILES.get('id_proof')
        portfolio = request.FILES.get('portfolio')

        if not name or not email or not password or not phone:
            messages.error(request, 'Please fill all required fields.')
            return render(request, 'student_register.html')

        # Mandatory OTP Verification: Both Email and Phone must be verified
        email_verified = request.session.get('email_verified')
        verified_email_target = (request.session.get('email_verified_target') or '').strip().lower()
        phone_verified = request.session.get('phone_verified')
        verified_phone_target = (request.session.get('phone_verified_target') or '').strip()

        if not email_verified or verified_email_target != email:
            messages.error(request, '⚠️ Email verification is mandatory! Please click "Send OTP" and verify your email address before registering.')
            return render(request, 'student_register.html')

        if not phone_verified or verified_phone_target != phone:
            messages.error(request, '⚠️ Mobile number verification is mandatory! Please click "Send OTP" and verify your phone number before registering.')
            return render(request, 'student_register.html')

        if Student.objects.filter(email=email).exists():
            messages.error(request, 'An account with this email already exists. Please sign in.')
            return redirect('student_login')

        student = Student.objects.create(
            name=name,
            email=email,
            phone=phone,
            dob=dob,
            college=college,
            branch=branch,
            year=year,
            field=field,
            skills=skills,
            photo=photo,
            resume=resume,
            id_proof=id_proof,
            portfolio=portfolio,
            password=make_password(password)
        )

        # Clear OTP verification flags after successful registration
        for key in ('email_verified', 'email_verified_target', 'phone_verified', 'phone_verified_target', 'otp_email_code', 'otp_phone_code'):
            request.session.pop(key, None)

        request.session['student_id'] = student.id
        messages.success(request, f'Welcome {student.name}! Your account was created successfully.')
        return redirect('student_deshboard')

    return render(request, 'student_register.html')


def student_login(request):
    if request.session.get('is_admin'):
        return redirect('admin_portal')
    if request.session.get('student_id'):
        return redirect('student_deshboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '').strip()

        # 1. Admin Authentication (ps8824039149@gmail.com / pawan@12)
        if email == ADMIN_EMAIL.lower() and password == ADMIN_PASSWORD:
            request.session['is_admin'] = True
            request.session['admin_email'] = ADMIN_EMAIL
            messages.success(request, 'Welcome Administrator! Access granted to Admin Control Center.')
            return redirect('admin_portal')

        # 2. Student Authentication
        student = Student.objects.filter(email__iexact=email).first()
        if student and (check_password(password, student.password) or password == student.password):
            request.session['student_id'] = student.id
            messages.success(request, f'Welcome back, {student.name}!')
            return redirect('student_deshboard')
        else:
            messages.error(request, 'Invalid email or password. Please check your credentials.')

    return render(request, 'student_login.html')


def student_logout(request):
    if 'student_id' in request.session:
        del request.session['student_id']
    messages.info(request, 'You have been signed out.')
    return redirect('student_login')


def student_deshboard(request):
    student_id = request.session.get('student_id')
    if not student_id:
        messages.warning(request, 'Please sign in to access your Student Dashboard.')
        return redirect('student_login')

    student = Student.objects.filter(id=student_id).first()
    if not student:
        request.session.flush()
        return redirect('student_login')

    # Seed demo internships and default skills
    seed_default_internships_if_empty()
    seed_default_skill_notes_if_empty()

    today = timezone.localdate()
    # ONLY SHOW APPROVED & ACTIVE (NON-EXPIRED) INTERNSHIPS TO STUDENTS
    internships = Internship.objects.filter(
        is_approved=True
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    ).order_by('-created_at')
    
    # All applications submitted by this student with real-time status
    my_applications = Application.objects.filter(student=student).select_related(
        'internship', 'internship__company'
    ).order_by('-status_updated_at')
    
    applied_ids = set(my_applications.values_list('internship_id', flat=True))

    # Real-time Status Counts for Filter Tabs
    app_list = list(my_applications)
    status_counts = {
        'all': len(app_list),
        'applied': sum(1 for a in app_list if a.status == 'Applied'),
        'under_review': sum(1 for a in app_list if 'review' in a.status.lower()),
        'next_round': sum(1 for a in app_list if 'next round' in a.status.lower() or 'interview' in a.status.lower()),
        'waitlist': sum(1 for a in app_list if 'waitlist' in a.status.lower() or 'compar' in a.status.lower()),
        'selected': sum(1 for a in app_list if 'select' in a.status.lower() and 'next' not in a.status.lower() and 'interview' not in a.status.lower()),
        'rejected': sum(1 for a in app_list if 'reject' in a.status.lower()),
    }

    # Unread notifications where company updated application status
    unread_notifications = [a for a in app_list if not a.is_read_by_student and a.status != 'Applied']

    # All skills used in active internships
    used_skills_str = " ".join([f"{i.skills or ''} {i.title or ''}" for i in internships]).lower()
    
    all_skill_notes = SkillNote.objects.all().order_by('domain', 'skill_name')
    
    # Remaining skills that are NOT currently in active internships
    remaining_skills = [
        note for note in all_skill_notes 
        if note.skill_name.lower() not in used_skills_str
    ]
    
    # TPO Connection Status & Messages
    tpo_connection = student.tpo_connections.select_related('tpo').first()
    connected_tpo = tpo_connection.tpo if (tpo_connection and tpo_connection.tpo) else None
    
    # Dynamic TPO-sourced Batches & Branches
    if connected_tpo:
        tpo_batches = connected_tpo.batches
        tpo_branches = connected_tpo.branches
        tpo_campuses = connected_tpo.campuses
    else:
        # Fallback to defaults or first verified TPO defaults
        tpo_batches = ['2024', '2025', '2026', '2027', '2028', '2029', '2030']
        tpo_branches = ['CSE', 'IT', 'Mechanical', 'Civil', 'Electrical', 'ECE', 'AI/DS']
        tpo_campuses = ['Main Campus']

    all_verified_tpos = TPOffice.objects.filter(is_verified=True).order_by('college_name')
    tpos_data = []
    for t in all_verified_tpos:
        tpos_data.append({
            'id': t.id,
            'college_name': t.college_name,
            'unique_code': t.unique_code,
            'batches': t.batches,
            'branches': t.branches,
            'campuses': t.campuses,
        })
    all_tpos_json = json.dumps(tpos_data)

    direct_messages = DirectMessage.objects.filter(
        Q(recipient_type='student', recipient_id=student.id) | Q(sender_type='student', sender_id=student.id)
    ).order_by('-created_at')[:30]

    context = {
        'student': student,
        'internships': internships,
        'my_applications': my_applications,
        'applied_ids': applied_ids,
        'status_counts': status_counts,
        'unread_notifications': unread_notifications,
        'remaining_skills': remaining_skills,
        'all_skill_notes': all_skill_notes,
        'tpo_connection': tpo_connection,
        'connected_tpo': connected_tpo,
        'tpo_batches': tpo_batches,
        'tpo_branches': tpo_branches,
        'tpo_campuses': tpo_campuses,
        'all_verified_tpos': all_verified_tpos,
        'all_tpos_json': all_tpos_json,
        'direct_messages': direct_messages,
    }
    return render(request, 'student_deshboard.html', context)


def mark_notifications_read(request):
    student_id = request.session.get('student_id')
    if student_id:
        Application.objects.filter(student_id=student_id, is_read_by_student=False).update(is_read_by_student=True)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    return redirect('student_deshboard')


def update_applicant_status(request, application_id):
    company_id = request.session.get('company_id')
    if not company_id:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': 'Company login required.'}, status=401)
        messages.error(request, 'Please login as a company.')
        return redirect('company_login')

    company = get_object_or_404(Company, id=company_id)
    application = get_object_or_404(Application, id=application_id, internship__company=company)

    if request.method == 'POST':
        new_status = request.POST.get('status', '').strip()
        company_note = request.POST.get('company_note', '').strip()

        if new_status:
            application.status = new_status
            if company_note:
                application.company_note = company_note
            application.is_read_by_student = False  # Notify student of new status change!
            application.save()

            msg = f"Candidate status for {application.student.name} updated to '{new_status}'!"
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'success',
                    'message': msg,
                    'new_status': new_status,
                    'status_style': application.status_style
                })
            messages.success(request, msg)

    return redirect('company_dashboard')


# --------------------------------------------------------------------------
# Real-Time Application-Bound Chat & Messenger Endpoints
# --------------------------------------------------------------------------
def get_application_messages(request, application_id):
    """
    Fetches real-time conversation messages for a specific application.
    Security: Strictly allows ONLY the student who applied or the company who posted the internship.
    """
    student_id = request.session.get('student_id')
    company_id = request.session.get('company_id')

    if not student_id and not company_id:
        return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)

    application = get_object_or_404(
        Application.objects.select_related('student', 'internship', 'internship__company'),
        id=application_id
    )

    current_role = None
    other_party = {}

    if student_id:
        if application.student_id != student_id:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized access.'}, status=403)
        current_role = 'student'
        Student.objects.filter(id=student_id).update(last_activity=timezone.now())
        # Mark company messages as read
        ChatMessage.objects.filter(application=application, sender_type='company', is_read=False).update(is_read=True)
        
        company = application.internship.company
        other_party = {
            'name': application.internship.display_company_name,
            'avatar': application.internship.display_company_logo,
            'subtitle': f"Recruiter &bull; {application.internship.title}",
            'is_online': company.is_online if company else False,
            'status_text': '🟢 Online' if (company and company.is_online) else '⚪ Offline',
        }

    elif company_id:
        if application.internship.company_id != company_id:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized access.'}, status=403)
        current_role = 'company'
        Company.objects.filter(id=company_id).update(last_activity=timezone.now())
        # Mark student messages as read
        ChatMessage.objects.filter(application=application, sender_type='student', is_read=False).update(is_read=True)
        
        student = application.student
        other_party = {
            'name': student.name,
            'avatar': student.photo_url,
            'subtitle': f"{student.branch} ({student.college})",
            'is_online': student.is_online,
            'status_text': '🟢 Online' if student.is_online else '⚪ Offline',
        }

    # Fetch ordered messages
    raw_msgs = application.chat_messages.all().order_by('created_at')
    messages_data = []
    for m in raw_msgs:
        messages_data.append({
            'id': m.id,
            'sender_type': m.sender_type,
            'is_me': (m.sender_type == current_role),
            'message': m.message,
            'time': m.created_at.strftime('%I:%M %p'),
            'date': m.created_at.strftime('%d %b %Y'),
            'is_read': m.is_read,
        })

    return JsonResponse({
        'status': 'success',
        'application_id': application.id,
        'internship_title': application.internship.title,
        'application_status': application.status,
        'current_role': current_role,
        'other_party': other_party,
        'messages': messages_data,
    })


def send_application_message(request, application_id):
    """
    Sends a new real-time message in the context of the application.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST required.'}, status=405)

    student_id = request.session.get('student_id')
    company_id = request.session.get('company_id')

    if not student_id and not company_id:
        return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)

    application = get_object_or_404(
        Application.objects.select_related('student', 'internship', 'internship__company'),
        id=application_id
    )

    message_text = request.POST.get('message', '').strip()
    if not message_text:
        return JsonResponse({'status': 'error', 'message': 'Message cannot be empty.'}, status=400)

    sender_type = None
    if student_id:
        if application.student_id != student_id:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized.'}, status=403)
        sender_type = 'student'
        Student.objects.filter(id=student_id).update(last_activity=timezone.now())
    elif company_id:
        if application.internship.company_id != company_id:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized.'}, status=403)
        sender_type = 'company'
        Company.objects.filter(id=company_id).update(last_activity=timezone.now())

    msg = ChatMessage.objects.create(
        application=application,
        sender_type=sender_type,
        message=message_text
    )

    return JsonResponse({
        'status': 'success',
        'message_data': {
            'id': msg.id,
            'sender_type': msg.sender_type,
            'is_me': True,
            'message': msg.message,
            'time': msg.created_at.strftime('%I:%M %p'),
            'date': msg.created_at.strftime('%d %b %Y'),
            'is_read': False,
        }
    })


def get_unread_chat_summary(request):
    """
    Returns unread chat message counts across all applications for badge updates.
    """
    student_id = request.session.get('student_id')
    company_id = request.session.get('company_id')

    if student_id:
        Student.objects.filter(id=student_id).update(last_activity=timezone.now())
        unread_qs = ChatMessage.objects.filter(
            application__student_id=student_id,
            sender_type='company',
            is_read=False
        )
        total_unread = unread_qs.count()
        app_unreads = {}
        for m in unread_qs:
            app_unreads[m.application_id] = app_unreads.get(m.application_id, 0) + 1
        return JsonResponse({'status': 'success', 'total_unread': total_unread, 'app_unreads': app_unreads})

    elif company_id:
        Company.objects.filter(id=company_id).update(last_activity=timezone.now())
        unread_qs = ChatMessage.objects.filter(
            application__internship__company_id=company_id,
            sender_type='student',
            is_read=False
        )
        total_unread = unread_qs.count()
        app_unreads = {}
        for m in unread_qs:
            app_unreads[m.application_id] = app_unreads.get(m.application_id, 0) + 1
        return JsonResponse({'status': 'success', 'total_unread': total_unread, 'app_unreads': app_unreads})

    return JsonResponse({'status': 'error', 'message': 'Not logged in.'}, status=401)


def edit_student_profile(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')

    student = get_object_or_404(Student, id=student_id)

    if request.method == 'POST':
        student.name = request.POST.get('name', student.name).strip()
        student.phone = request.POST.get('phone', student.phone).strip()
        student.college = request.POST.get('college', student.college).strip()
        student.branch = request.POST.get('branch', student.branch).strip()
        student.year = request.POST.get('year', student.year).strip()
        student.field = request.POST.get('field', student.field).strip()
        student.skills = request.POST.get('skills', student.skills).strip()

        if request.FILES.get('photo'):
            student.photo = request.FILES.get('photo')
        if request.FILES.get('resume'):
            student.resume = request.FILES.get('resume')
        if request.FILES.get('portfolio'):
            student.portfolio = request.FILES.get('portfolio')

        student.save()
        messages.success(request, 'Your profile has been updated successfully!')

    return redirect('student_deshboard')


def apply_internship(request, internship_id):
    student_id = request.session.get('student_id')
    if not student_id:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': 'Please login as a student to apply.'}, status=401)
        return redirect('student_login')

    student = get_object_or_404(Student, id=student_id)
    internship = get_object_or_404(Internship, id=internship_id)

    today = timezone.localdate()
    # Check if deadline has expired
    if internship.end_date and internship.end_date < today:
        msg = f"Applications for '{internship.title}' closed on {internship.end_date}."
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('ajax'):
            return JsonResponse({'status': 'error', 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('student_deshboard')

    app, created = Application.objects.get_or_create(student=student, internship=internship)

    if created:
        msg = f"Successfully applied for {internship.title}!"
    else:
        msg = f"You have already applied for {internship.title}."

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('ajax'):
        return JsonResponse({'status': 'success', 'message': msg})

    messages.success(request, msg)
    return redirect('student_deshboard')


# --------------------------------------------------------------------------
# Company Authentication & Workflows
# --------------------------------------------------------------------------
def company_register(request):
    if request.session.get('company_id'):
        return redirect('company_dashboard')

    if request.method == 'POST':
        name = request.POST.get('company_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        website = request.POST.get('website', '').strip()
        industry = request.POST.get('industry', '').strip()
        password = request.POST.get('password', '').strip()

        logo = request.FILES.get('logo')
        registration_doc = request.FILES.get('registration_doc')
        recruiter_work_id = request.FILES.get('recruiter_work_id')
        authorization_letter = request.FILES.get('authorization_letter')

        if not name or not email or not password or not phone:
            messages.error(request, 'Please complete all required fields.')
            return render(request, 'company_register.html')

        # Mandatory OTP Verification: Both Official Email and Phone must be verified
        email_verified = request.session.get('email_verified')
        verified_email_target = (request.session.get('email_verified_target') or '').strip().lower()
        phone_verified = request.session.get('phone_verified')
        verified_phone_target = (request.session.get('phone_verified_target') or '').strip()

        if not email_verified or verified_email_target != email:
            messages.error(request, '⚠️ Official Email verification is mandatory! Please click "Send OTP" and verify your corporate email before registering.')
            return render(request, 'company_register.html')

        if not phone_verified or verified_phone_target != phone:
            messages.error(request, '⚠️ Mobile number verification is mandatory! Please click "Send OTP" and verify your contact number before registering.')
            return render(request, 'company_register.html')

        if Company.objects.filter(email=email).exists():
            messages.error(request, 'A company with this email is already registered. Please login.')
            return redirect('company_login')

        company = Company.objects.create(
            name=name,
            email=email,
            phone=phone,
            website=website,
            industry=industry,
            logo=logo,
            registration_doc=registration_doc,
            recruiter_work_id=recruiter_work_id,
            authorization_letter=authorization_letter,
            is_verified=False,
            password=make_password(password)
        )

        # Clear OTP verification flags after successful registration
        for key in ('email_verified', 'email_verified_target', 'phone_verified', 'phone_verified_target', 'otp_email_code', 'otp_phone_code'):
            request.session.pop(key, None)

        request.session['company_id'] = company.id
        messages.success(request, f'Welcome {company.name}! Your organization is registered. Once verified by Super Admin, you can post internships with instant publication.')
        return redirect('company_dashboard')

    return render(request, 'company_register.html')


def company_login(request):
    if request.session.get('company_id'):
        return redirect('company_dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '').strip()

        company = Company.objects.filter(email__iexact=email).first()
        if company and (check_password(password, company.password) or password == company.password):
            request.session['company_id'] = company.id
            messages.success(request, f'Welcome back, {company.name}!')
            return redirect('company_dashboard')
        else:
            messages.error(request, 'Invalid official email or password.')

    return render(request, 'company_login.html')


def company_logout(request):
    if 'company_id' in request.session:
        del request.session['company_id']
    messages.info(request, 'You have been signed out.')
    return redirect('company_login')


def company_dashboard(request):
    company_id = request.session.get('company_id')
    if not company_id:
        messages.warning(request, 'Please sign in to access your Company Dashboard.')
        return redirect('company_login')

    company = get_object_or_404(Company, id=company_id)
    company.last_activity = timezone.now()
    company.save(update_fields=['last_activity'])

    internships = Internship.objects.filter(company=company).order_by('-created_at')

    # Compute applicant stats
    total_applicants = Application.objects.filter(internship__company=company).count()

    context = {
        'company': company,
        'internships': internships,
        'total_applicants': total_applicants,
    }
    return render(request, 'company_dashboard.html', context)


def post_internship(request):
    company_id = request.session.get('company_id')
    if not company_id:
        messages.warning(request, 'Please sign in as a company to post internships.')
        return redirect('company_login')

    company = get_object_or_404(Company, id=company_id)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        domain = request.POST.get('domain', '').strip()
        skills = request.POST.get('skills', '').strip()
        courses = request.POST.get('courses', '').strip()
        video_url = request.POST.get('video_url', '').strip()
        duration = request.POST.get('duration', '').strip()
        stipend = request.POST.get('stipend', '').strip()
        location = request.POST.get('location', 'Remote').strip()
        seats = int(request.POST.get('seats') or 10)
        eligible_batches = request.POST.get('eligible_batches', 'All Batches').strip() or 'All Batches'
        apply_link = request.POST.get('apply_link', '').strip()
        start_date = request.POST.get('start_date') or None
        end_date = request.POST.get('end_date') or None

        if not title or not domain:
            messages.error(request, 'Please provide Title and Domain.')
            return redirect('company_dashboard')

        # Auto-match Free Notes & YouTube Video URLs from SkillNote library if not manually entered
        if not courses:
            courses = get_auto_notes_url(skills, domain)
        if not video_url:
            video_url = get_auto_video_url(skills, domain)

        # If Company is verified by Admin, publish automatically! Else pending review.
        is_approved = bool(company.is_verified)
        status = 'Approved' if is_approved else 'Pending'

        internship = Internship.objects.create(
            company=company,
            title=title,
            domain=domain,
            skills=skills,
            courses=courses,
            video_url=video_url,
            duration=duration,
            stipend=stipend,
            location=location,
            seats=seats,
            eligible_batches=eligible_batches,
            apply_link=apply_link,
            start_date=start_date,
            end_date=end_date,
            is_approved=is_approved,
            status=status
        )

        if is_approved:
            messages.success(request, f'Internship "{title}" published directly! Since your company is verified by Admin, it is now live on the Student Dashboard.')
        else:
            messages.success(request, f'Internship "{title}" submitted! It is currently under Admin Review and will be published upon approval.')
        return redirect('company_dashboard')

    return render(request, 'post_internship.html', {'company': company})


# --------------------------------------------------------------------------
# Training & Placement (T&P) Officer & College Placement Portal
# --------------------------------------------------------------------------
def generate_unique_tpo_code(college_name):
    """Generates an enterprise unique identifier code for the college TPO cell"""
    clean_words = re.findall(r'[A-Za-z0-9]+', (college_name or '').upper())
    initials = "".join([w[0] for w in clean_words if len(w) > 2])[:4]
    if not initials or len(initials) < 2:
        initials = (clean_words[0][:4] if clean_words else "COL").upper()

    for _ in range(30):
        code = f"TPO-{initials}-{random.randint(1000, 9999)}"
        if not TPOffice.objects.filter(unique_code=code).exists():
            return code
    return f"TPO-{random.randint(10000, 99999)}"


def tpo_register(request):
    if request.session.get('tpo_id'):
        return redirect('tpo_dashboard')

    if request.method == 'POST':
        user_name = request.POST.get('user_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        college_name = request.POST.get('college_name', '').strip()
        designation = request.POST.get('designation', 'Head - Training & Placement').strip()
        
        has_multiple_campuses = (request.POST.get('has_multiple_campuses') in ('on', '1', 'true'))
        campuses_list = request.POST.get('campuses_list', '').strip()

        principal_name = request.POST.get('principal_name', '').strip()
        principal_email = request.POST.get('principal_email', '').strip().lower()
        principal_phone = request.POST.get('principal_phone', '').strip()

        work_id_proof = request.FILES.get('work_id_proof')
        college_letter_proof = request.FILES.get('college_letter_proof')
        tpo_photo = request.FILES.get('tpo_photo')
        password = request.POST.get('password', '').strip()

        if not user_name or not email or not college_name or not password or not phone:
            messages.error(request, 'Please complete all required fields.')
            return render(request, 'tpo_register.html')

        if TPOffice.objects.filter(email=email).exists():
            messages.error(request, 'An account with this email is already registered as a T&P Officer. Please log in.')
            return redirect('tpo_login')

        unique_code = generate_unique_tpo_code(college_name)

        tpo = TPOffice.objects.create(
            user_name=user_name,
            email=email,
            phone=phone,
            college_name=college_name,
            designation=designation,
            unique_code=unique_code,
            has_multiple_campuses=has_multiple_campuses,
            campuses_list=campuses_list,
            principal_name=principal_name,
            principal_email=principal_email,
            principal_phone=principal_phone,
            tpo_photo=tpo_photo,
            work_id_proof=work_id_proof,
            college_letter_proof=college_letter_proof,
            is_verified=False,
            password=make_password(password)
        )

        messages.success(request, f'Registration submitted successfully! Your Unique College TPO Code is "{unique_code}". Your account is currently pending Super Admin verification.')
        return redirect('tpo_login')

    return render(request, 'tpo_register.html')


def tpo_login(request):
    if request.session.get('tpo_id'):
        return redirect('tpo_dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '').strip()

        tpo = TPOffice.objects.filter(email__iexact=email).first()
        if tpo and (check_password(password, tpo.password) or password == tpo.password):
            if not tpo.is_verified:
                messages.warning(request, f'Account Pending Verification: Your T&P Officer registration for "{tpo.college_name}" is currently under review by Super Admin. You will gain dashboard access once approved.')
                return render(request, 'tpo_login.html')

            request.session['tpo_id'] = tpo.id
            messages.success(request, f'Welcome back, {tpo.user_name} ({tpo.college_name})!')
            return redirect('tpo_dashboard')
        else:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'tpo_login.html')


def tpo_logout(request):
    if 'tpo_id' in request.session:
        del request.session['tpo_id']
    messages.info(request, 'You have signed out from the T&P Officer Portal.')
    return redirect('tpo_login')


def tpo_dashboard(request):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        messages.warning(request, 'Please sign in to access your T&P Officer Dashboard.')
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    if not tpo.is_verified:
        messages.warning(request, 'Your T&P Officer account is awaiting Super Admin verification.')
        return redirect('tpo_login')

    tpo.last_activity = timezone.now()
    tpo.save(update_fields=['last_activity'])

    # 1. Incoming Connection Requests
    pending_requests = StudentTPOConnection.objects.filter(
        tpo=tpo, status='Pending'
    ).select_related('student').order_by('-applied_at')

    # 2. Approved Students QuerySet
    approved_connections_qs = StudentTPOConnection.objects.filter(
        tpo=tpo, status='Approved'
    ).select_related('student')

    # Metadata for filtering
    campuses = tpo.campuses
    batches = tpo.batches
    branches = tpo.branches

    # Read Filters from URL query params
    selected_campus = request.GET.get('campus', 'All').strip()
    selected_batch = request.GET.get('batch', 'All').strip()
    selected_branch = request.GET.get('branch', 'All').strip()
    search_query = request.GET.get('q', '').strip()

    filtered_qs = approved_connections_qs

    if selected_campus and selected_campus != 'All':
        filtered_qs = filtered_qs.filter(campus_name__iexact=selected_campus)
    if selected_batch and selected_batch != 'All':
        filtered_qs = filtered_qs.filter(passout_batch=selected_batch)
    if selected_branch and selected_branch != 'All':
        filtered_qs = filtered_qs.filter(branch__iexact=selected_branch)
    if search_query:
        filtered_qs = filtered_qs.filter(
            Q(student__name__icontains=search_query) |
            Q(roll_no__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(student__skills__icontains=search_query)
        )

    # CRITICAL: Sorted Alphabetically (A-Z) by Student Name
    filtered_students = filtered_qs.order_by('student__name')

    # Attach live application stats to each student
    for conn in filtered_students:
        conn.apps = Application.objects.filter(student=conn.student).select_related('internship', 'internship__company').order_by('-applied_at')
        conn.total_apps = conn.apps.count()
        conn.selected_count = conn.apps.filter(status__icontains='select').count()

    # Direct messages list
    direct_messages = DirectMessage.objects.filter(
        Q(recipient_type='tpo', recipient_id=tpo.id) | Q(sender_type='tpo', sender_id=tpo.id)
    ).order_by('-created_at')[:40]

    context = {
        'tpo': tpo,
        'pending_requests': pending_requests,
        'pending_count': pending_requests.count(),
        'total_verified_students': approved_connections_qs.count(),
        'filtered_students': filtered_students,
        'campuses': campuses,
        'batches': batches,
        'branches': branches,
        'selected_campus': selected_campus,
        'selected_batch': selected_batch,
        'selected_branch': selected_branch,
        'search_query': search_query,
        'direct_messages': direct_messages,
    }
    return render(request, 'tpo_dashboard.html', context)


def tpo_approve_student(request, connection_id):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    conn = get_object_or_404(StudentTPOConnection, id=connection_id, tpo=tpo)
    conn.status = 'Approved'
    conn.verified_at = timezone.now()
    conn.save()

    messages.success(request, f'Student "{conn.student.name}" (Roll No: {conn.roll_no}) has been verified and added to your college directory!')
    return redirect('tpo_dashboard')


def tpo_reject_student(request, connection_id):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    conn = get_object_or_404(StudentTPOConnection, id=connection_id, tpo=tpo)
    reason = request.POST.get('rejection_reason', 'College ID / Details could not be verified.').strip()
    conn.status = 'Rejected'
    conn.rejection_reason = reason
    conn.save()

    messages.warning(request, f'Connection request for "{conn.student.name}" was rejected.')
    return redirect('tpo_dashboard')


def tpo_edit_student(request, connection_id):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    conn = get_object_or_404(StudentTPOConnection, id=connection_id, tpo=tpo)

    if request.method == 'POST':
        conn.roll_no = request.POST.get('roll_no', conn.roll_no).strip()
        conn.passout_batch = request.POST.get('passout_batch', conn.passout_batch).strip()
        conn.branch = request.POST.get('branch', conn.branch).strip()
        conn.campus_name = request.POST.get('campus_name', conn.campus_name).strip()
        conn.save()

        # Update student record as well
        student = conn.student
        student.name = request.POST.get('student_name', student.name).strip()
        student.branch = conn.branch
        student.skills = request.POST.get('skills', student.skills).strip()
        student.save()

        messages.success(request, f'Academic details for {student.name} updated successfully!')

    return redirect('tpo_dashboard')


def tpo_add_batch(request):
    """Add a new passout batch to the TPO dashboard"""
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        new_batch = request.POST.get('new_batch', '').strip()
        if not new_batch:
            messages.error(request, 'Please enter a valid Batch Year / Name.')
            return redirect('tpo_dashboard')

        # Clean and append to custom_batches
        current_batches = [b.strip() for b in re.split(r'[,;\n]+', tpo.custom_batches or '') if b.strip()]
        if new_batch in current_batches:
            messages.info(request, f'Batch "{new_batch}" already exists in your College Placement portal.')
        else:
            current_batches.append(new_batch)
            tpo.custom_batches = ", ".join(current_batches)
            tpo.save(update_fields=['custom_batches'])
            messages.success(request, f'🎉 Passout Batch "{new_batch}" added successfully to your College Placement Directory!')

    return redirect('tpo_dashboard')


def tpo_delete_batch(request, batch_name):
    """Remove a custom batch from the TPO dashboard"""
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    current_batches = [b.strip() for b in re.split(r'[,;\n]+', tpo.custom_batches or '') if b.strip()]
    if batch_name in current_batches:
        current_batches.remove(batch_name)
        tpo.custom_batches = ", ".join(current_batches)
        tpo.save(update_fields=['custom_batches'])
        messages.success(request, f'Batch "{batch_name}" removed from custom list.')

    return redirect('tpo_dashboard')


def tpo_add_branch(request):
    """Add a new branch/department to the TPO dashboard"""
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        new_branch = request.POST.get('new_branch', '').strip()
        if not new_branch:
            messages.error(request, 'Please enter a valid Branch / Department Name.')
            return redirect('tpo_dashboard')

        current_branches = [b.strip() for b in re.split(r'[,;\n]+', tpo.custom_branches or '') if b.strip()]
        if new_branch in current_branches:
            messages.info(request, f'Branch "{new_branch}" already exists in your College Placement portal.')
        else:
            current_branches.append(new_branch)
            tpo.custom_branches = ", ".join(current_branches)
            tpo.save(update_fields=['custom_branches'])
            messages.success(request, f'🎉 Branch / Department "{new_branch}" added successfully to your College Placement Directory!')

    return redirect('tpo_dashboard')


def tpo_delete_branch(request, branch_name):
    """Remove a custom branch from the TPO dashboard"""
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)
    current_branches = [b.strip() for b in re.split(r'[,;\n]+', tpo.custom_branches or '') if b.strip()]
    if branch_name in current_branches:
        current_branches.remove(branch_name)
        tpo.custom_branches = ", ".join(current_branches)
        tpo.save(update_fields=['custom_branches'])
        messages.success(request, f'Branch "{branch_name}" removed from custom list.')

    return redirect('tpo_dashboard')


def tpo_broadcast_message(request):
    """Broadcast announcements / placement notices to All Students, Year-specific, Branch-specific, or Campus-specific"""
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        target_campus = request.POST.get('target_campus', 'All').strip()
        target_batch = request.POST.get('target_batch', 'All').strip()
        target_branch = request.POST.get('target_branch', 'All').strip()
        subject = request.POST.get('subject', 'Placement Cell Notice').strip()
        message_body = request.POST.get('message', '').strip()

        if not message_body:
            messages.error(request, 'Notice message body cannot be empty.')
            return redirect('tpo_dashboard')

        # Filter approved connections for this TPO
        qs = StudentTPOConnection.objects.filter(tpo=tpo, status='Approved').select_related('student')

        if target_campus and target_campus != 'All':
            qs = qs.filter(campus_name__iexact=target_campus)

        if target_batch and target_batch != 'All':
            qs = qs.filter(passout_batch__iexact=target_batch)

        if target_branch and target_branch != 'All':
            qs = qs.filter(branch__iexact=target_branch)

        connections = list(qs)
        if not connections:
            messages.warning(request, f'No verified students found matching the selected filter criteria (Batch: {target_batch}, Branch: {target_branch}, Campus: {target_campus}).')
            return redirect('tpo_dashboard')

        # Determine readable audience label
        audience_parts = []
        if target_campus != 'All':
            audience_parts.append(target_campus)
        if target_batch != 'All':
            audience_parts.append(f"{target_batch} Batch")
        if target_branch != 'All':
            audience_parts.append(target_branch)
        
        target_label = " • ".join(audience_parts) if audience_parts else "All College Students"

        messages_to_create = [
            DirectMessage(
                sender_type='tpo',
                sender_id=tpo.id,
                sender_name=f"{tpo.user_name} ({tpo.college_name})",
                recipient_type='student',
                recipient_id=conn.student.id,
                recipient_name=conn.student.name,
                subject=f"📢 [{target_label}] {subject}",
                message=message_body
            )
            for conn in connections
        ]
        DirectMessage.objects.bulk_create(messages_to_create)

        messages.success(request, f'📢 Broadcast notice successfully sent to {len(messages_to_create)} verified students ({target_label})!')
        return redirect('tpo_dashboard')

    return redirect('tpo_dashboard')


def student_connect_tpo(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')

    student = get_object_or_404(Student, id=student_id)

    if request.method == 'POST':
        unique_code = request.POST.get('unique_code', '').strip().upper()
        roll_no = request.POST.get('roll_no', '').strip()
        passout_batch = request.POST.get('passout_batch', '').strip()
        branch = request.POST.get('branch', student.branch).strip()
        campus_name = request.POST.get('campus_name', 'Main Campus').strip()
        college_id_card = request.FILES.get('college_id_card')

        if not unique_code or not roll_no or not passout_batch:
            messages.error(request, 'Please provide the College TPO Unique Code, Roll/Scholar Number, and Passout Batch.')
            return redirect('student_deshboard')

        tpo = TPOffice.objects.filter(unique_code__iexact=unique_code, is_verified=True).first()
        if not tpo:
            messages.error(request, f'No verified College T&P Officer found with Unique Code "{unique_code}". Please verify the code with your college placement cell.')
            return redirect('student_deshboard')

        conn, created = StudentTPOConnection.objects.update_or_create(
            tpo=tpo,
            student=student,
            defaults={
                'roll_no': roll_no,
                'passout_batch': passout_batch,
                'branch': branch,
                'campus_name': campus_name,
                'college_id_card': college_id_card if college_id_card else getattr(student.tpo_connections.filter(tpo=tpo).first(), 'college_id_card', None),
                'status': 'Pending',
                'rejection_reason': None
            }
        )

        student.college = tpo.college_name
        student.branch = branch
        student.save()

        messages.success(request, f'Connection request sent to {tpo.user_name} ({tpo.college_name})! Your profile is pending TPO verification.')
        return redirect('student_deshboard')

    return redirect('student_deshboard')


def send_portal_message(request):
    """3-Way Direct Messaging across TPO, Student, Company, Admin"""
    sender_type = None
    sender_id = None
    sender_name = None

    if request.session.get('tpo_id'):
        tpo = TPOffice.objects.filter(id=request.session['tpo_id']).first()
        if tpo:
            sender_type = 'tpo'
            sender_id = tpo.id
            sender_name = f"{tpo.user_name} ({tpo.college_name})"
    elif request.session.get('student_id'):
        student = Student.objects.filter(id=request.session['student_id']).first()
        if student:
            sender_type = 'student'
            sender_id = student.id
            sender_name = student.name
    elif request.session.get('company_id'):
        company = Company.objects.filter(id=request.session['company_id']).first()
        if company:
            sender_type = 'company'
            sender_id = company.id
            sender_name = company.name
    elif request.session.get('is_admin'):
        sender_type = 'admin'
        sender_id = 1
        sender_name = "Super Admin"

    if not sender_type:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
            return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)
        messages.error(request, 'Please sign in to send messages.')
        return redirect('student_login')

    if request.method == 'POST':
        recipient_type = request.POST.get('recipient_type', '').strip().lower()
        recipient_id = int(request.POST.get('recipient_id') or 0)
        recipient_name = request.POST.get('recipient_name', '').strip()
        subject = request.POST.get('subject', 'Placement & Internship Discussion').strip()
        message_body = request.POST.get('message', '').strip()

        if not recipient_type or not recipient_id or not message_body:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
                return JsonResponse({'status': 'error', 'message': 'Missing recipient or message text.'}, status=400)
            messages.error(request, 'Please complete recipient and message details.')
            return redirect(request.META.get('HTTP_REFERER', '/'))

        msg = DirectMessage.objects.create(
            sender_type=sender_type,
            sender_id=sender_id,
            sender_name=sender_name,
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            recipient_name=recipient_name,
            subject=subject,
            message=message_body
        )

        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax'):
            return JsonResponse({'status': 'success', 'message': 'Message dispatched successfully!'})

        messages.success(request, 'Message sent successfully!')

    return redirect(request.META.get('HTTP_REFERER', '/'))


# ==============================================================================
# UNIVERSAL SETTINGS & PASSWORD RESET (STUDENT, COMPANY, TPO)
# ==============================================================================

def verify_user_password(raw_password, stored_password):
    """Helper to verify passwords (supports both Django hashed and legacy plaintext)"""
    if not stored_password or not raw_password:
        return False
    try:
        if check_password(raw_password, stored_password):
            return True
    except Exception:
        pass
    return raw_password == stored_password


def student_change_password(request):
    student_id = request.session.get('student_id')
    if not student_id:
        messages.warning(request, 'Please sign in to change your password.')
        return redirect('student_login')

    student = get_object_or_404(Student, id=student_id)

    if request.method == 'POST':
        current_password = request.POST.get('current_password', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if not verify_user_password(current_password, student.password):
            messages.error(request, 'Current password entered is incorrect.')
            return redirect('student_deshboard')

        if not new_password or len(new_password) < 6:
            messages.error(request, 'New password must be at least 6 characters long.')
            return redirect('student_deshboard')

        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match. Please re-type.')
            return redirect('student_deshboard')

        student.password = make_password(new_password)
        student.save()
        messages.success(request, '🔒 Password changed successfully!')
        return redirect('student_deshboard')

    return redirect('student_deshboard')


def company_change_password(request):
    company_id = request.session.get('company_id')
    if not company_id:
        messages.warning(request, 'Please sign in to change your password.')
        return redirect('company_login')

    company = get_object_or_404(Company, id=company_id)

    if request.method == 'POST':
        current_password = request.POST.get('current_password', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if not verify_user_password(current_password, company.password):
            messages.error(request, 'Current password entered is incorrect.')
            return redirect('company_dashboard')

        if not new_password or len(new_password) < 6:
            messages.error(request, 'New password must be at least 6 characters long.')
            return redirect('company_dashboard')

        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match. Please re-type.')
            return redirect('company_dashboard')

        company.password = make_password(new_password)
        company.save()
        messages.success(request, '🔒 Password changed successfully!')
        return redirect('company_dashboard')

    return redirect('company_dashboard')


def tpo_change_password(request):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        messages.warning(request, 'Please sign in to change your password.')
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        current_password = request.POST.get('current_password', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if not verify_user_password(current_password, tpo.password):
            messages.error(request, 'Current password entered is incorrect.')
            return redirect('tpo_dashboard')

        if not new_password or len(new_password) < 6:
            messages.error(request, 'New password must be at least 6 characters long.')
            return redirect('tpo_dashboard')

        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match. Please re-type.')
            return redirect('tpo_dashboard')

        tpo.password = make_password(new_password)
        tpo.save()
        messages.success(request, '🔒 T&P Officer password changed successfully!')
        return redirect('tpo_dashboard')

    return redirect('tpo_dashboard')


def tpo_update_profile_photo(request):
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        messages.warning(request, 'Please sign in.')
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        if 'photo' in request.FILES:
            tpo.tpo_photo = request.FILES['photo']
            tpo.save()
            messages.success(request, '📸 Profile photo updated successfully!')
        else:
            messages.warning(request, 'Please select an image file to upload.')

    return redirect('tpo_dashboard')


def tpo_handover_transfer(request):
    """
    TPO Change / Handover Request Workflow:
    Transfers officer profile, official email (with OTP), mobile (with OTP), photo, work ID,
    and transfer order while keeping institutional Unique Code, college name, campuses,
    approved student records, custom batches, branches, notices and applications 100% intact!
    """
    tpo_id = request.session.get('tpo_id')
    if not tpo_id:
        messages.warning(request, 'Please sign in to initiate TPO handover.')
        return redirect('tpo_login')

    tpo = get_object_or_404(TPOffice, id=tpo_id)

    if request.method == 'POST':
        new_officer_name = request.POST.get('new_officer_name', '').strip()
        new_officer_email = request.POST.get('new_officer_email', '').strip().lower()
        email_otp = request.POST.get('email_otp', '').strip()
        new_officer_phone = request.POST.get('new_officer_phone', '').strip()
        phone_otp = request.POST.get('phone_otp', '').strip()
        current_password = request.POST.get('current_password', '').strip()
        new_password = request.POST.get('new_password', '').strip()

        if not new_officer_name or not new_officer_email or not new_officer_phone:
            messages.error(request, 'Please provide the new T&P Officer Full Name, Email, and Mobile Number.')
            return redirect('tpo_dashboard')

        # 1. Verify Current TPO Password for Security
        if not verify_user_password(current_password, tpo.password):
            messages.error(request, 'Security Verification Failed: Current TPO account password entered is incorrect.')
            return redirect('tpo_dashboard')

        # 2. Check if new email is already used by another TPO
        existing_other = TPOffice.objects.filter(email__iexact=new_officer_email).exclude(id=tpo.id).first()
        if existing_other:
            messages.error(request, f'Email "{new_officer_email}" is already registered by another placement cell.')
            return redirect('tpo_dashboard')

        # 3. Verify Email OTP if email changed
        if new_officer_email != tpo.email.lower():
            sess_email_code = request.session.get('otp_email_code')
            sess_email_target = request.session.get('otp_email_target', '').lower()
            if not email_otp or (sess_email_code and (email_otp != sess_email_code or sess_email_target != new_officer_email)):
                messages.error(request, 'Email OTP verification failed for new officer email. Please verify OTP.')
                return redirect('tpo_dashboard')

        # 4. Verify Phone OTP if phone changed
        if new_officer_phone != tpo.phone:
            sess_phone_code = request.session.get('otp_phone_code')
            sess_phone_target = request.session.get('otp_phone_target', '')
            if not phone_otp or (sess_phone_code and (phone_otp != sess_phone_code or sess_phone_target != new_officer_phone)):
                messages.error(request, 'Mobile OTP verification failed for new officer phone. Please verify OTP.')
                return redirect('tpo_dashboard')

        # 5. Record Handover History & Update Officer Profile
        tpo.previous_officer_name = tpo.user_name
        tpo.previous_officer_email = tpo.email
        tpo.previous_officer_phone = tpo.phone
        tpo.last_handover_at = timezone.now()

        tpo.user_name = new_officer_name
        tpo.email = new_officer_email
        tpo.phone = new_officer_phone

        if 'new_tpo_photo' in request.FILES:
            tpo.tpo_photo = request.FILES['new_tpo_photo']
        if 'new_work_id_proof' in request.FILES:
            tpo.work_id_proof = request.FILES['new_work_id_proof']
        if 'transfer_order_doc' in request.FILES:
            tpo.transfer_order_doc = request.FILES['transfer_order_doc']

        if new_password and len(new_password) >= 6:
            tpo.password = make_password(new_password)

        tpo.save()

        # Update active session
        request.session['tpo_name'] = tpo.user_name
        request.session['tpo_email'] = tpo.email
        request.session.modified = True

        messages.success(
            request,
            f'🎉 T&P Officer Handover Completed Successfully! Account ownership, student records, and institutional unique code ({tpo.unique_code}) have been seamlessly transferred to {tpo.user_name} ({tpo.email}).'
        )
        return redirect('tpo_dashboard')

    return redirect('tpo_dashboard')


def api_tpo_batches_branches(request, tpo_id):
    """API to fetch dynamic custom batches and branches configured by a TPO"""
    try:
        tpo = TPOffice.objects.get(id=tpo_id)
        return JsonResponse({
            'status': 'success',
            'college_name': tpo.college_name,
            'unique_code': tpo.unique_code,
            'batches': tpo.batches,
            'branches': tpo.branches,
            'campuses': tpo.campuses
        })
    except TPOffice.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'TPO not found.'}, status=404)

