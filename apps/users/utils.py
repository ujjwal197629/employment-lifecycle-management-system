from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from rest_framework.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import uuid

from apps.users.models import User, VerificationId, Visitor

def send_invitation_email(invitation):
    if settings.DEBUG:
        invite_link = f"{settings.FRONTEND_URL}/accept-invitation/{invitation.token}"
    else:
        invite_link = f"{settings.FE_BASE}/accept-invitation/{invitation.token}"
    full_name = invitation.full_name
    sender = invitation.inviter.full_name
    context = {
        'invite_link': invite_link,
        'sender': sender,
        'full_name': full_name,
    }
    html_message = render_to_string('email/invitation_email.html', context)
    plain_message = strip_tags(html_message)
    try:
        email = EmailMultiAlternatives(
            subject="You are invited to join as a recruiter!",
            body=plain_message,
            to=[invitation.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send()
    except Exception as e:
        print(f"An error occurred when sending email: {e}")
        
def invite_candidate(user, request=None):
    user_id = user.id
    if settings.DEBUG:
        invite_link = f"{settings.FRONTEND_URL}/accept-invitation/?user_id={user_id}"
    else:
        invite_link = f"{settings.FE_BASE}/accept-invitation/?user_id={user_id}"
    context = {
        'invite_link': invite_link,
        'full_name': user.full_name,
        'inviter':  request.user.full_name if request else None,
    }
    html_message = render_to_string("email/invite_candidate.html", context)
    plain_message = strip_tags(html_message)
    try:
        email = EmailMultiAlternatives(
            subject = "Join to view your application process!",
            body = plain_message,
            to = [user.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send()
    except Exception as e:
        print(f"An error occured when sending email: {e}")
        
def generate_new_invitation_token():
    return str(uuid.uuid4())

def create_user_from_visitor(visitor):
    if not isinstance(visitor, Visitor):
        raise ValidationError("Provided object is not a Visitor instance")

    if User.objects.filter(email=visitor.email).exists():
        raise ValidationError("A user with this email already exists")
    
    with transaction.atomic():
        user = User(
            email = visitor.email,
            full_name = visitor.full_name,
            user_type = "Candidate",
            country = visitor.country,
            home_address = visitor.home_address,
            bio= visitor.bio,
            date_of_birth = visitor.date_of_birth,
            gender = visitor.gender,
            listing_manpower = visitor.visited_manpower,
            introduction_video = visitor.introduction_video,
            nationality = visitor.nationality,
            country_code = visitor.country_code,
            phone_number = visitor.phone_number,
            profile_picture = visitor.profile_picture,
            cv = visitor.cv,
            professional_summary = visitor.professional_summary,
            otp_verified = False,
            is_staff = False,
            is_superuser = False,
            registered_using_google_auth = False,
            approval_status = "Pending"
        )
        user.save()
        
        user.skills.set(visitor.skills.all())
        user.languages.set(visitor.languages.all())
        
        for education in visitor.visitor_educations.all():
            education.visitor = None
            education.user = user
            education.save()
        
        for experience in visitor.visitor_experiences.all():
            experience.visitor = None
            experience.user = user
            experience.save()
            
        try:
            verification_id = visitor.visitor_verification_id
            verification_id.visitor = None
            verification_id.user = user
            verification_id.save()
        except VerificationId.DoesNotExist:
            pass
        visitor.delete()
    
    return user