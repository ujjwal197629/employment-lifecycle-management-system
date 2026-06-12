import random
import uuid
from datetime import datetime, timedelta
from django.core.exceptions import ValidationError
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.fields.jsonb import JSONField
from django.db import models
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# from apps.users.utils import archive_user
from versatileimagefield.fields import VersatileImageField, PPOIField

from adapters import Email

# from apps.job.models import Company
from .constants import LANGUAGES
from apps.job.constants import COUNTRIES
from apps.adminapi.models import Interview

# from apps.job.models import Skill
from core.config import OTP_VALID_DURATION
from core.libs.images import warm
from core.libs.models import TimeStampModel
from django.contrib.postgres.fields import ArrayField
from .managers import CustomUserManager


GENDER_CHOICES = [("Male", "Male"), ("Female", "Female"), ("Other", "Other")]

LANGUAGE_CHOICES = [(x, x) for x in LANGUAGES]
OTP_TYPE_CHOICES = [
    ("Registration", "Registration"),
    ("Password Reset", "Password Reset"),
]


class Language(models.Model):
    name = models.CharField(
        max_length=255, choices=LANGUAGE_CHOICES, blank=True, null=True
    )
    
    def __str__(self) -> str:
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("email address"), unique=True)
    username = models.CharField(max_length=255, unique=True)
    user_type = models.CharField(
        max_length=255,
        choices=[("Candidate", "Candidate"), ("Recruiter", "Recruiter"), ("Admin", "Admin")],
        default="Candidate",
    )
    skills = models.ManyToManyField("job.Skill", related_name="+", blank=True)
    languages = models.ManyToManyField(Language, related_name="+", blank=True)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    login_count = models.BigIntegerField(default=0)

    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    otp_verified = models.BooleanField(default=False)

    country = models.CharField(
        max_length=255, blank=True, null=True, choices=[(x, x) for x in COUNTRIES]
    )
    home_address = models.CharField(max_length=1000, blank=True, null=True)
    bio = models.TextField(null=True, blank=True)
    occupation = models.CharField(max_length=255, blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=16, choices=GENDER_CHOICES, blank=True, null=True
    )
    full_name = models.CharField(max_length=255, blank=True, null=True)
    first_name = models.CharField(max_length=255, blank=True, null=True)
    middle_name = models.CharField(max_length=255, null=True, blank=True)
    last_name = models.CharField(max_length=255, blank=True, null=True)
    cv = models.FileField(upload_to="users/documents", blank=True, null=True)
    introduction_video = models.FileField(
        upload_to="users/introduction_videos/", blank=True, null=True
    )
    nationality = models.CharField(max_length=255, blank=True, null=True)
    country_code = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=255, unique=True, null=True)
    profile_picture = VersatileImageField(
        upload_to="users/profile_pics/", blank=True, null=True
    )
    dp_url = models.URLField(max_length=1000, blank=True, null=True)
    registered_using_google_auth = models.BooleanField(
        default=False, blank=True, null=True
    )
    cv = models.FileField(upload_to="users/cvs/", blank=True, null=True)
    professional_summary = models.TextField(blank=True, null=True)
    listing_manpower = models.ForeignKey(
        "job.Company", on_delete=models.CASCADE, related_name="applicants",blank=True, null=True
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="recruiters",blank=True, null=True)
    approval_status = models.CharField(
        max_length=255,
        choices=[
            ("Pending", "Pending"),
            ("Verifying", "Verifying"),
            ("Approved", "Approved"),
            ("Rejected", "Rejected"),
        ],
        default="Pending",
    )

    SIZES = {
        "profile_picture": {
            "small": "thumbnail__320x180",
            "medium": "thumbnail__640x360",
        }
    }

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    password_changed_on = models.DateField(default=timezone.now)
    is_deleted = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def get_login_response(self):
        try:
            verification_status = self.verification_id.approval_status
        except VerificationId.DoesNotExist:
            verification_status = None
            
        try:
            permission = self.permission
            can_manage_jobs = permission.can_manage_jobs
            can_manage_applicants = permission.can_manage_applicants
            can_edit_company = permission.can_edit_company
            can_manage_recruiters = permission.can_manage_recruiters
            can_manage_visitors = permission.can_manage_visitors
            
        except UserPermissions.DoesNotExist:
            can_manage_jobs = False
            can_manage_applicants = False
            can_edit_company = False
            can_manage_recruiters = False
            can_manage_visitors = False
        
        res = {
            "id": str(self.id),
            "otp_verified": self.otp_verified,
            "email": self.email,
            "full_name": self.full_name,
            "nationality": self.nationality or "",
            "phone_number": self.phone_number or "",
            "username": self.username,
            "user_type": self.user_type,
            "company_details_filled": self.company_details_filled,
            "is_profile_complete": self.is_profile_complete,
            "approval_status": self.approval_status,
            "verification_status": verification_status,
            "can_manage_jobs": can_manage_jobs,
            "can_manage_applicants": can_manage_applicants,
            "can_edit_company": can_edit_company,
            "can_manage_recruiters": can_manage_recruiters,
            "can_manage_visitors": can_manage_visitors,
        }
        return res

    def first_login(self):
        if self.login_count == 1:
            return True
        return False

    def __str__(self):
        return self.email

    def generate_username(self):
        low = 1000
        high = 9999
        if self.full_name:
            first_name = self.full_name.split(" ")[0]
        elif self.email:
            first_name = self.email.split("@")[0]
        cleaned_first_name = "".join(filter(str.isalnum, first_name))
        match = True
        count = 0
        while match:
            random_number = random.randint(low, high)
            username = f"{cleaned_first_name.lower()}{random_number}"
            count += 1
            if count > (high - low):
                raise AssertionError(
                    "No unique usernames are available. Please Increase your limit."
                )
            if not User.objects.filter(username=username).exists():
                match = False
        return username

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.generate_username()
        super().save(*args, **kwargs)

    @property
    def job_applications(self):
        return self.applications.all()

    @property
    def can_apply(self):
        if Interview.objects.filter(
            application__applicant=self, status="Passed"
        ).exists():
            return False
        return True

    @property
    def company_details_filled(self):
        return self.company is not None

    @property
    def applications_count(self):
        return self.applications.count()

    @property
    def interview_invites_count(self):
        return Interview.objects.filter(application__applicant=self).count()

    @property
    def interviews_completed_count(self):
        return (
            Interview.objects.filter(application__applicant=self)
            .exclude(status="Scheduled")
            .count()
        )

    @property
    def job_offers_count(self):
        # TODO
        return 1

    @property
    def jobs_accepted_count(self):
        # TODO
        return 1

    @property
    def last_job_posted(self):
        return (
            # TODO may be select_related and prefetch_related
            self.created_jobs.order_by("-created_at").first().created_at.date()
            if self.created_jobs.count()
            else ""
        )

    @property
    def allow_password_change(self):
        today = timezone.now().date()
        # import ipdb; ipdb.set_trace()
        return (today - self.password_changed_on) >= timezone.timedelta(days=30)

    @property
    def is_profile_complete(self):
        user_fields = [
            self.full_name,
            self.phone_number,
            self.nationality,
            self.gender,
            self.country,
            self.home_address,
            self.skills,
            self.languages,
        ]

        user_fields_exists = all(user_fields)
        education_exists = self.educations.exists()
        return user_fields_exists and education_exists

    @property
    def is_cv_complete(self):
        # return (
        #     CV.objects.get(user=self).is_cv_complete
        #     if CV.objects.filter(user=self).exists()
        #     else False
        # )
        return CV.objects.filter(user=self).exists()

    @property
    def password_change_available_date(self):
        return self.password_changed_on + timedelta(days=30)

    @property
    def approved_jobs(self):
        return self.created_jobs.filter(approval_status="Approved")

    def soft_delete(self, *args, **kwargs):
        self.is_deleted = True
        self.save()

    def hard_delete(self, *args, **kwargs):
        ArchivedUser.archive_user(self)
        super(User, self).delete(*args, **kwargs)

    def __str__(self):
        return self.username


class Visitor(models.Model):
    email = models.EmailField(_("email address"))
    skills = models.ManyToManyField("job.Skill", related_name="+", blank=True)
    languages = models.ManyToManyField(Language, related_name="+", blank=True)
    country = models.CharField(
        max_length=255, blank=True, null=True, choices=[(x, x) for x in COUNTRIES]
    )
    home_address = models.CharField(max_length=1000, blank=True, null=True)
    bio = models.TextField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=16, choices=GENDER_CHOICES, blank=True, null=True
    )
    full_name = models.CharField(max_length=255, blank=True, null=True)
    introduction_video = models.FileField(
        upload_to="visitors/introduction_videos/", blank=True, null=True
    )
    nationality = models.CharField(max_length=255, blank=True, null=True)
    country_code = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=255, blank=True, null=True)
    profile_picture = VersatileImageField(
        upload_to="visitors/profile_pics/", blank=True, null=True
    )
    cv = models.FileField(upload_to="visitors/cvs/", blank=True, null=True)
    professional_summary = models.TextField(blank=True, null=True)
    visited_manpower = models.ForeignKey(
        "job.Company", on_delete=models.CASCADE, related_name="visitors", null=True
    )
    other_documents = models.FileField(upload_to="visitors/documents", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    SIZES = {
        "profile_picture": {
            "small": "thumbnail__320x180",
            "medium": "thumbnail__640x360",
        }
    }


class Certificate(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="certificates"
    )
    certificate_title = models.CharField(max_length=255, blank=True, null=True)
    received_date = models.DateField(null=True)
    institution_name = models.CharField(max_length=255, blank=True, null=True)


class Other(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)


class OTP(TimeStampModel):
    otp = models.IntegerField()
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="otps")
    otp_type = models.CharField(
        max_length=255, choices=OTP_TYPE_CHOICES, null=True, blank=True
    )
    is_used = models.BooleanField(default=False)

    @property
    def is_expired(self):
        if (timezone.now() - self.created_at).seconds > OTP_VALID_DURATION:
            return True
        return False

    @classmethod
    def create(cls, user_id: int, type: str):
        otp_length = settings.OTP_LENGTH
        start = int("1" + "0" * (otp_length - 1))
        end = int("9" * otp_length)
        if settings.DEBUG:
            code = int("1" * otp_length)
        else:
            code = random.randint(start, end)
        otp = cls.objects.create(otp=code, user_id=user_id, otp_type=type)
        return otp

    class Meta:
        ordering = ["-created_at"]


class Setting(models.Model):
    user = models.OneToOneField(User, related_name="setting", on_delete=models.CASCADE)

    # Interview settings
    allow_push_notification = models.BooleanField(default=False, blank=True)
    notification_sound = models.BooleanField(default=False, blank=True)
    job_notification = models.BooleanField(default=False, blank=True)
    interview_notification = models.BooleanField(default=False, blank=True)

    def __str__(self) -> str:
        return f"{self.user.full_name}-Settings"


class Experience(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="experiences",
        blank=True,
        null=True,
    )
    visitor = models.ForeignKey(
        Visitor,
        on_delete=models.CASCADE,
        related_name="visitor_experiences",
        blank=True,
        null=True,
    )
    position_name = models.CharField(max_length=50)
    started_date = models.DateField()
    ended_date = models.DateField()
    company_name = models.CharField(max_length=50)
    email_or_phone_number = models.CharField(max_length=32, blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    
    def clean(self):
        if not self.user and not self.visitor:
            raise ValidationError("Either  user or visitor must be selected")
        
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

class Education(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="educations", blank=True, null=True
    )
    visitor = models.ForeignKey(
        Visitor,
        on_delete=models.CASCADE,
        related_name="visitor_educations",
        blank=True,
        null=True,
    )
    course_name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    institution_name = models.CharField(max_length=255, default="")
    university_certificate = models.FileField(
        upload_to="users/certificates/", blank=True, null=True
    )
    currently_running = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    
    def clean(self):
        if not self.user and not self.visitor:
            raise ValidationError("Either  user or visitor must be selected")
        
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class VerificationId(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="verification_id",
        blank=True,
        null=True,
    )
    visitor = models.OneToOneField(
        Visitor,
        on_delete=models.CASCADE,
        related_name="visitor_verification_id",
        blank=True,
        null=True,
    )
    father_name = models.CharField(max_length=50, blank=True, null=True)
    passport_number = models.CharField(
        max_length=50, unique=True, blank=True, null=True
    )
    citizenship_number = models.CharField(
        max_length=50, unique=True, blank=True, null=True
    )
    date_of_birth = models.DateField(blank=True, null=True)
    issued_date = models.DateField(blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)
    scanned_file = models.FileField(upload_to="users/documents/", blank=True, null=True)
    is_valid = models.BooleanField(default=False)
    approval_status = models.CharField(
        max_length=255,
        choices=[
            ("Pending", "Pending"),
            ("Verifying", "Verifying"),
            ("Approved", "Approved"),
            ("Rejected", "Rejected"),
        ],
        default="Pending",
    )
    def clean(self):
        if not self.user and not self.visitor:
            raise ValidationError("Either  user or visitor must be selected")
        
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

@receiver(models.signals.post_save, sender=User)
def warm_images(sender, instance, **kwargs):
    warm(instance)


class UserData(models.Model):
    full_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=10, unique=True)
    password = models.CharField(max_length=50)


class RequestLog(TimeStampModel):
    endpoint = models.CharField(
        max_length=1000, null=True
    )  # The url the user requested
    user = models.CharField(max_length=255)  # User that made request, if authenticated
    response_code = models.PositiveSmallIntegerField()  # Response status code
    method = models.CharField(max_length=10, null=True)  # Request method
    remote_address = models.CharField(max_length=1000, null=True)  # IP address of user
    exec_time = models.IntegerField(null=True)  # Time taken to create the response
    date = models.DateTimeField(auto_now=True)  # Date and time of request
    body_response = models.TextField(null=True)  # Response data
    body_request = models.TextField(null=True)  # Request data


class FcmToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="fcm_tokens")
    token = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class CV(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="user_cv")
    user_info = models.JSONField(default=dict, blank=True)
    educations = ArrayField(models.JSONField(), default=list, blank=True)
    experiences = ArrayField(models.JSONField(), default=list, blank=True)
    professional_summary = models.TextField(blank=True, null=True)
    skills = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    languages = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    certificates = ArrayField(models.JSONField(), default=list, blank=True)
    photo = VersatileImageField("Photo", upload_to="photo/")
    others = ArrayField(models.JSONField(), default=list, blank=True)

    SIZES = {
        "photo": {
            "small": "thumbnail__320x180",
            "medium": "thumbnail__640x360",
        }
    }

    @property
    def is_cv_complete(self):
        return True if self.completion_percentage == 100 else False

    @property
    def completion_percentage(self):
        fields = [
            "user_info",
            "educations",
            "experiences",
            "professional_summary",
            "skills",
            "languages",
            "certificates",
        ]

        total_fields = len(fields)
        completed_fields = 0

        for field in fields:
            value = getattr(self, field)
            if field == "professional_summary":
                if value:
                    completed_fields += 1
            else:
                if value and len(value) > 0:
                    completed_fields += 1

        return (completed_fields / total_fields) * 100


class ArchivedUser(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("email address"))
    username = models.CharField(max_length=255)
    user_type = models.CharField(max_length=255)
    date_joined = models.DateTimeField()
    last_login = models.DateTimeField(null=True, blank=True)
    login_count = models.BigIntegerField(default=0)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    otp_verified = models.BooleanField(default=False)
    country = models.CharField(max_length=255, blank=True, null=True)
    home_address = models.CharField(max_length=1000, blank=True, null=True)
    bio = models.TextField(null=True, blank=True)
    occupation = models.CharField(max_length=255, blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=16, blank=True, null=True)
    full_name = models.CharField(max_length=255, blank=True, null=True)
    first_name = models.CharField(max_length=255, blank=True, null=True)
    middle_name = models.CharField(max_length=255, null=True, blank=True)
    last_name = models.CharField(max_length=255, blank=True, null=True)
    cv = models.FileField(upload_to="archived_users/cvs/", blank=True, null=True)
    introduction_video = models.FileField(
        upload_to="archived_users/introduction_videos/", blank=True, null=True
    )
    nationality = models.CharField(max_length=255, blank=True, null=True)
    country_code = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=255, null=True)
    profile_picture = VersatileImageField(
        upload_to="archived_users/profile_pics/", blank=True, null=True
    )
    dp_url = models.URLField(max_length=1000, blank=True, null=True)
    registered_using_google_auth = models.BooleanField(
        default=False, blank=True, null=True
    )
    company_details_filled = models.BooleanField(default=False)
    professional_summary = models.TextField(blank=True, null=True)
    approval_status = models.CharField(max_length=255, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    password_changed_on = models.DateField()

    skills = models.ManyToManyField(
        "job.Skill", related_name="archived_users", blank=True
    )
    languages = models.ManyToManyField(
        Language, related_name="archived_users", blank=True
    )
    education_ids = ArrayField(
        models.BigIntegerField(blank=True, null=True), default=list
    )
    experience_ids = ArrayField(
        models.BigIntegerField(blank=True, null=True), default=list
    )
    certificate_ids = ArrayField(
        models.BigIntegerField(blank=True, null=True), default=list
    )
    cv_id = models.BigIntegerField(blank=True, null=True)
    job_view_ids = ArrayField(
        models.BigIntegerField(blank=True, null=True), default=list
    )

    def __str__(self):
        return self.username

    @classmethod
    def archive_user(cls, instance):
        archived_user = cls.objects.create(
            id=instance.id,
            email=instance.email,
            username=instance.username,
            user_type=instance.user_type,
            date_joined=instance.date_joined,
            last_login=instance.last_login,
            login_count=instance.login_count,
            is_staff=instance.is_staff,
            is_superuser=instance.is_superuser,
            otp_verified=instance.otp_verified,
            country=instance.country,
            home_address=instance.home_address,
            bio=instance.bio,
            occupation=instance.occupation,
            date_of_birth=instance.date_of_birth,
            gender=instance.gender,
            full_name=instance.full_name,
            first_name=instance.first_name,
            middle_name=instance.middle_name,
            last_name=instance.last_name,
            cv=instance.cv,
            introduction_video=instance.introduction_video,
            nationality=instance.nationality,
            country_code=instance.country_code,
            phone_number=instance.phone_number,
            profile_picture=instance.profile_picture,
            dp_url=instance.dp_url,
            registered_using_google_auth=instance.registered_using_google_auth,
            company_details_filled=instance.company_details_filled,
            professional_summary=instance.professional_summary,
            approval_status=instance.approval_status,
            created_at=instance.created_at,
            updated_at=instance.updated_at,
            password_changed_on=instance.password_changed_on,
        )

        archived_user.skills.set(instance.skills.all())
        archived_user.languages.set(instance.languages.all())
        
class Invitation(models.Model):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, null=True)
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    inviter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_invitations")
    status = models.CharField(
        max_length=255,
        choices=[
            ("Pending", "Pending"),
            ("Accepted", "Accepted"),
            ("Expired", "Expired"),
        ],
        default="Pending",
    )
    invited_at = models.DateTimeField(auto_now_add=True)
    can_manage_jobs = models.BooleanField(default=False)
    can_manage_applicants = models.BooleanField(default=False)
    can_edit_company = models.BooleanField(default=False)
    can_manage_recruiters = models.BooleanField(default=False)
    can_manage_visitors = models.BooleanField(default=False)
    
    def is_expired(self):
        expiration_time = self.invited_at + timedelta(minutes=15)
        return timezone.now() > expiration_time
    
class UserPermissions(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="permission")
    can_manage_jobs =  models.BooleanField(default=False)
    can_manage_applicants = models.BooleanField(default=False)
    can_edit_company = models.BooleanField(default=False)
    can_manage_recruiters = models.BooleanField(default=False)
    can_manage_visitors = models.BooleanField(default=False)