from datetime import datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import ProgrammingError, models
from django_ckeditor_5.fields import CKEditor5Field
from versatileimagefield.fields import VersatileImageField
from django.utils import timezone

User = get_user_model()

from django.contrib.auth import get_user_model

User = get_user_model()

from django.utils.html import strip_tags

from core.libs.models import TimeStampModel

from .constants import (
    AGE_GROUPS,
    APPLICATION_STAGES,
    APPLICATION_STAGES_MAP,
    APPLICATION_STATUS,
    COUNTRIES,
    EDUCATION_LEVELS,
    EMPLOYMENT_TYPES,
    ENGLISH_PROFICIENCY_LEVELS,
    EXPERIENCES,
    GENDERS,
    JOB_LOCATIONS,
    NOTIFICATION_TYPES,
)

COUNTRY_CHOICES = [(x, x) for x in COUNTRIES].insert(0, ("Any", "Any"))
JOB_LOCATION_CHOICES = [(x, x) for x in JOB_LOCATIONS]
ENGLISH_PROFICIENCY_LEVEL_CHOICES = [(x, x) for x in ENGLISH_PROFICIENCY_LEVELS]
GENDER_CHOICES = [(x, x) for x in GENDERS]
AGE_GROUP_CHOICES = [(x, x) for x in AGE_GROUPS]
EDUCATION_LEVEL_CHOICES = [(x, x) for x in EDUCATION_LEVELS]
STATUS_CHOICES = [(x, x) for x in APPLICATION_STATUS]
NOTIFICATION_TYPE_CHOICES = [(x, x) for x in NOTIFICATION_TYPES]


class Industry(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.name

    class Meta:
        verbose_name_plural = "Industries"


class Company(TimeStampModel):
    # recruiter = models.OneToOneField(
    #     User,
    #     on_delete=models.CASCADE,
    #     related_name="company",
    #     null=True,
    #     blank=True,
    # )
    logo = VersatileImageField(upload_to="companies/logo/", blank=True, null=True)
    name = models.CharField(max_length=255)
    country = models.CharField(max_length=255, choices=COUNTRY_CHOICES)
    address = models.CharField(max_length=1000)
    industry = models.ForeignKey(
        Industry,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="companies",
    )
    phone_number = models.CharField(max_length=10, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    facebook = models.URLField(blank=True, null=True)
    instagram = models.URLField(blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)
    document = models.FileField(upload_to="companies/document", blank=True, null=True)
    vat_no = models.CharField(max_length=20, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    registered_date = models.DateField(blank=True, null=True)
    ticket_visa_provision = models.CharField(
        max_length=255,
        choices=[
            ("All paid", "All Paid"),
            ("Free visa", "Free visa"),
            ("Free ticket", "Free ticket"),
            ("Free visa and ticket", "Free visa and ticket"),
        ],
        default="All paid",
    )
    is_verified = models.BooleanField(default=False)
    permission_number = models.CharField(max_length=255, blank=True, null=True)
    approval_status = models.CharField(
        max_length=32,
        choices=[
            ("Pending", "Pending"),
            ("Approved", "Approved"),
            ("Rejected", "Rejected"),
        ],
        default="Pending",
    )

    # proprietary_datails
    proprietor_name = models.CharField(max_length=255, blank=True, null=True)
    proprietor_address = models.CharField(max_length=1000, blank=True, null=True)
    proprietor_phone_number = models.CharField(max_length=16, blank=True, null=True)

    def __str__(self) -> str:
        return self.name

    @property
    def jobs_posted(self):
        return self.jobs.count()

    @property
    def vacancies_count(self):
        open_jobs = self.jobs.filter(status="Open")
        total = sum(job.total_avialable_positions for job in open_jobs)
        return total
    
    @property
    def approved_jobs_count(self):
        return self.jobs.filter(approval_status="Approved").count()

    @property
    def total_employees(self):
        # TODO: calculate
        return 10

    class Meta:
        verbose_name_plural = "Companies"


class Designation(models.Model):
    name = models.CharField(max_length=255)
    short_name = models.CharField(max_length=32, blank=True, null=True)

    def __str__(self) -> str:

        return self.name


class Skill(models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self) -> str:
        return self.name


class Benefit(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.name


class Qualification(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.name

class Job(TimeStampModel):
    REQUIRED_EXPERIENCE_CHOICES = [(x, x) for x in EXPERIENCES]
    EMPLOYMENT_TYPE_CHOICES = [(x, x) for x in EMPLOYMENT_TYPES]

    DEFAULT_STAGE_DATA = {
        "interview": {},
        "medical": {},
        "police_report": {},
        "shram": {},
        "orientation": {},
        "ticket": {},
    }

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs", null=True) #This field specifies manpower. don't confuse it with foreign companies
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="created_jobs"
    )
    free_ticket = models.BooleanField(default=False)
    free_visa = models.BooleanField(default=False)
    overtime_available = models.BooleanField(default=False)
    company_name = models.CharField(max_length=255, null=True, blank=True)
    country = models.CharField(max_length=255, default="Nepal")
    company_location = models.CharField(max_length=255, null=True, blank=True)
    title = models.CharField(max_length=255)
    description = CKEditor5Field(config_name="extends", blank=True, null=True)
    working_hours = models.CharField(max_length=50)
    salary_offered = models.FloatField()
    employment_type = models.CharField(
        max_length=255,
        choices=EMPLOYMENT_TYPE_CHOICES,
        default=EMPLOYMENT_TYPE_CHOICES[0][0],
    )
    initial_investment = models.FloatField(default=0)
    job_document = models.FileField(upload_to="jobs/documents", null=True, blank=True)
    job_location = models.CharField(
        max_length=255, choices=JOB_LOCATION_CHOICES, default=JOB_LOCATION_CHOICES[0][0]
    )
    total_available_positions = models.PositiveIntegerField(default=1)
    preferred_gender = models.CharField(
        max_length=255, choices=GENDER_CHOICES, default="Any"
    )
    preferred_age_group = models.CharField(
        max_length=255, choices=AGE_GROUP_CHOICES, default="Any"
    )
    is_deleted = models.BooleanField(default=False)

    preferred_nationality = models.CharField(
        max_length=255, choices=COUNTRY_CHOICES, default="Any"
    )
    preferred_educational_qualification = models.CharField(
        max_length=255, choices=EDUCATION_LEVEL_CHOICES, default="Any"
    )
    skills = models.ManyToManyField(Skill, related_name="jobs", blank=True)
    qualifications = models.ManyToManyField(
        Qualification, related_name="jobs", blank=True
    )
    months_to_process = models.IntegerField(default=0)
    image = models.ImageField(upload_to="jobs/images/", blank=True, null=True)
    approval_status = models.CharField(
        max_length=255,
        choices=[
            ("Pending", "Pending"),
            ("Approved", "Approved"),
            ("Rejected", "Rejected"),
        ],
        default="Approved",
    )
    status = models.CharField(
        max_length=255, choices=[("Open", "Open"), ("Closed", "Closed")], default="Open"
    )
    visibility = models.CharField(max_length=255, choices = [
        ("Post", "Post"),
        ("Save", "Save"),
    ], default="Save")
    experience_required = models.CharField(
        max_length=255, choices=REQUIRED_EXPERIENCE_CHOICES, default="Any"
    )
    contract_period = models.CharField(max_length=255, blank=True, null=True)
    lot_number = models.CharField(max_length=255, blank=True, null=True)
    lot_approved_date = models.DateField(blank=True, null=True)
    is_accomodation_available = models.BooleanField(default=False)
    is_food_available = models.BooleanField(default=False)
    stage_data = models.JSONField(default=dict, blank=True)
    
    # TODO: Create model for jobstage. (job, stage{"name", "order"})

    @property
    def time_to_process(self):
        return f"{self.months_to_process} months"

    @property
    def monthly_salary(self):
        return self.salary_offered

    @property
    def annual_salary(self):
        return self.monthly_salary * 12

    def __str__(self) -> str:
        return f"{self.id} : {self.title}"

    @classmethod
    def available_countries(klass):
        try:
            countries = klass.objects.values_list("country", flat=True).distinct()
            return [(x, x) for x in countries]
        except ProgrammingError:
            return []

    @property
    def total_applicants(self):
        # TODO it's a related name for the foreign key of jobapplication model
        return self.applications.count() or 0

    @property
    def applicants(self):
        # TODO
        return self.applications.all()

    @property
    def location(self):

        # TODO   not confirm
        if self.company_location and self.country:
            return f"{self.company_location}, {self.country}"
        elif self.company_location and not self.country:
            return self.company_location
        elif not self.company_location and self.country:
            return self.country
        return "N/A"

    @property
    def published_date(self):
        return self.created_at.date()

    @property
    def recommended_jobs(self):
        # TODO
        return self.__class__.objects.all()[:5]

    @classmethod
    def experience_list(klass):
        return EXPERIENCES

    @classmethod
    def job_types(klass):
        return EMPLOYMENT_TYPES

    @classmethod
    def trending_jobs(klass):
        # TODO: logic
        # return self..order_by("created_at")
        return (
            klass.approved_jobs()
            .annotate(application_count=models.Count("applications"))
            .exclude(application_count=0)
            .order_by("-application_count")
        )

    @classmethod
    def approved_jobs(klass):
        return klass.objects.filter(approval_status="Approved")

    @classmethod
    def rejected_jobs(klass):
        return klass.objects.filter(approval_status="Rejected")

    @property
    def visa_ticket_provision(self):
        if self.free_visa and self.free_ticket:
            return "Free visa and ticket"
        elif self.free_visa:
            return "Free visa"
        elif self.free_ticket:
            return "Free ticket"
        return "All Paid"
    
class JobStage(models.Model):
    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name="stages"
    )
    order = models.IntegerField()
    name = models.CharField(max_length=255)
    stage_data = models.JSONField(default=dict, blank=True)
    
    def __str__(self):
        return self.name

class JobApplication(models.Model):
    applicant = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="applications"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    date_applied = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="Applied")
    first_visit = models.BooleanField(default=False)

    def __str__(self):
        # TODO
        return f"{self.applicant.email} - {self.job.title}"

    @property
    def applied_date(self):
        return self.date_applied.date()

    @property
    def current_stage(self):
        try:
            return self.application_stage.current_stage
        except:
            return ""

    @property
    def applying_country(self):
        return self.job.country or ""

    @property
    def has_interview(self):
        return True if self.interview else False

    class Meta:
        unique_together = ("applicant", "job")


class ApplicationStage(models.Model):
    APPLICATION_STAGE_CHOICES = [(x, x) for x in APPLICATION_STAGES]
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="application_stage"
    )
    current_stage = models.CharField(
        max_length=255, choices=APPLICATION_STAGE_CHOICES, blank=True, null=True
    )
    medical_data = models.JSONField(default=dict, blank=True)
    medical_available_by_manpower = models.BooleanField(default=False)
    medical_document = models.FileField(
        upload_to="medical_documents", blank=True, null=True
    )
    police_report_data = models.JSONField(default=dict, blank=True)
    police_report_document = models.FileField(
        upload_to="police_report_documents", blank=True, null=True
    )
    shram_data = models.JSONField(default=dict, blank=True)
    orientation_data = models.JSONField(blank=True, default=dict)
    orientation_document = models.FileField(
        upload_to="orientation_documents", blank=True, null=True
    )
    ticket_data = models.JSONField(blank=True, default=dict)

    @property
    def current_stage_id(self):
        try:
            return APPLICATION_STAGES_MAP[self.current_stage]
        except KeyError:
            return 0

    @property
    def stage_data(self):
        stage_data = {}
        stage_data["current_stage_id"] = self.current_stage_id
        stage_data["first_visit"] = self.application.first_visit
        # stage_data["first_visit"] = True

        stage_data["job"] = {
            "title": self.application.job.title,
            "id": self.application.job.id,
        }
        # stage_data["job_title"] = self.application.job.titleact
        stage_data["company_name"] = self.application.job.created_by.company.name
        job_stage_data = self.application.job.stage_data
        # stage_data["stage_datata"] = {}
        data = {}

        try:
            interview_obj = self.application.interview
            attrs = [
                "interview_date",
                "interview_time",
                "interview_type",
                "location",
                "phone_number",
                "email",
                "link",
            ]
            obj = {}
            # res = [obj[attr] = getattr(interview_obj, attr) for attr in attrs]
            for attr in attrs:
                obj[attr] = getattr(interview_obj, attr, "")
            data["interview"] = obj
        except:
            data["interview"] = {}

        if job_stage_data.get("medical"):
            data["medical"] = job_stage_data.get("medical")
            try:
                data["medical"]["file"] = self.medical_document.url
            except ValueError:
                pass
            medical_flag = data["medical"].get("medical_provided_by_manpower", None)
            if not medical_flag:
                data["medical"]["medical_provided_by_manpower"] = False
        if job_stage_data.get("police_report"):
            data["police_report"] = job_stage_data.get("police_report")
            try:
                data["police_report"]["file"] = self.police_report_document.url
            except ValueError:
                pass
        if job_stage_data.get("shram"):
            data["shram"] = job_stage_data.get("shram")
            # stage_data["shram"]["file"] = self.shram_document.url
        if job_stage_data.get("orientation"):
            data["orientation"] = job_stage_data.get("orientation")
            try:
                data["orientation"]["file"] = self.orientation_document.url
            except ValueError:
                pass
        if job_stage_data.get("ticket"):
            data["ticket"] = job_stage_data.get("ticket")
            try:
                data["ticket"]["file"] = self.medical_document.url
            except ValueError:
                pass
        stage_data["stage_data"] = data
        return stage_data


class Notification(TimeStampModel):
    users = models.ManyToManyField(User, related_name="notifications", blank=True)
    heading = models.CharField(max_length=50)
    body = models.TextField()
    notification_event = models.CharField(
        max_length=50, choices=NOTIFICATION_TYPE_CHOICES, default="Other"
    )
    link = models.CharField(max_length=1000, blank=True, null=True)
    read_by = models.ManyToManyField(
        User, related_name="read_notifications", blank=True
    )
    extra_data = models.JSONField(default=dict)

    """def __str__(self):
        return self.company.name"""

    @property
    def notice_delivery_gap(self):
        hour_difference = timezone.now() - self.created_at
        return f"{hour_difference} days ago"

    @property
    def notification_gap(self):  # for upward decorator like yesterday, today, etc.
        # if self.notification_event == "Created":
        #     hour_difference = (datetime.now() - self.created_at).hour
        # else:
        #     hour_difference = datetime.now().hour - self.updated_at.hour

        hour_difference = (timezone.now() - self.created_at).days
        print(hour_difference)
        # import ipdb; ipdb.set_trace()
        if hour_difference < 1:
            return "Today"

        elif hour_difference == 1:
            return "Yesterday"

        elif hour_difference > 1 and hour_difference <= 7:
            return "This Week"

        # elif hour_difference >= 24 * 7 and hour_difference < 24 * 7 * 2:
        #     return "2 Weeks ago"

        # elif hour_difference >= 24 * 7 * 2 and hour_difference < 24 * 7 * 3:
        #     return "3 Weeks ago"

        # elif hour_difference >= 24 * 30:
        #     return "1 Month ago"

        return "Older"

    def push_to_devices(self, devices):
        from firebase_admin.messaging import Message, send

        print("Devices", devices)
        extra_data = self.extra_data
        target_id = extra_data.get("id", None)
        message_data = {
            "id": str(self.id),
            "title": self.heading,
            "body": strip_tags(self.body),
            "target_id": str(target_id),
            "event": self.notification_event,
        }
        for device in devices:
            fcm_message = Message(token=device.registration_id, data=message_data)
            try:
                res = send(fcm_message)
            except:
                print("Error!!!!!!!!!!")

    @classmethod
    def perform_create(cls, data, users):
        from fcm_django.models import FCMDevice

        notification = cls.objects.create(**data)
        notification.users.set(users)
        if users.count():
            devices_to_send = FCMDevice.objects.filter(user__in=users)
        else:
            devices_to_send = FCMDevice.objects.all()
        notification.push_to_devices(devices_to_send)

    @classmethod
    def create(cls, event: str, data: dict):

        if event == "add_job":
            """
            {
                "job_title": "asdfadfasdf",
                "manpower": "",
                "job_id": 12            }
            """
            notification_data = {
                "heading": "New Job Added",
                "body": f"<p>A new job position <strong>{data.get('job_title')}</strong> has been posted by the manpower company <strong>{data.get('manpower')}</strong>. You can check out the details and apply if interested.</p>",
                "notification_event": "Job_Created",
                "link": f"/jobs/{data.get('job_id')}",
                "extra_data": {"id": data.get("job_id")},
            }
            users_to_send = User.objects.filter(user_type__iexact="candidate")

        # Notification for job update
        elif event == "update_job":
            """
            {
                "job_title": "asdfadfasdf",
                "manpower": "",
                "job_id": 12
            }
            """

            notification_data = {
                "heading": "Job Updated!!",
                "body": f"<p>Details for job position <strong>{data.get('job_title')}</strong> have been updated by <strong>{data.get('manpower')}</strong>. Check it out now!.</p>",
                "notification_event": "Job_Updated",
                "link": f"/jobs/{data.get('job_id')}",
                "extra_data": {"id": data.get("job_id")},
            }
            users_to_send = User.objects.filter(user_type__iexact="candidate")

        # Notification for company creation
        elif event == "add_company":
            """
            {
                    "company_name": instance.name,
                    "company_id": instance.id,
                }
            """
            notification_data = {
                "heading": "New Company Added!!",
                "body": f"<p>A new recruiting company <strong>{data.get('company_name')}</strong> has joined our team. Check it out!.</p>",
                "notification_event": "Company_Created",
                "link": f"/companies/{data.get('company_id')}",
                "extra_data": {"id": data.get("company_id")},
            }
            users_to_send = User.objects.filter(user_type__iexact="candidate")

        # TODO: Notification for company update

        # Notification for job application
        elif event == "apply_job":
            """
            {
                "job_title": "asdfadfasdf",
                "recruiter_id": 2,
                "job_id": XX
            }
            """
            notification_data = {
                "heading": "New Application Received!",
                "body": f"<p>You have received a new application for the job {data.get('job_title')}.</p>",
                "notification_event": "Applied",
                "link": f"/applicant/{data.get('job_id')}",
                "extra_data": {"id": data.get("job_id")},
            }
            users_to_send = User.objects.filter(id=data.get("recruiter_id"))

        # Notification for Job application approval (specific user)
        elif event == "accept_application":
            """
            {
                "job_title": application.job.title,
                "manpower": application.job.created_by.company.name,
                "applicant_id" : 1
            }
            """
            notification_data = {
                "heading": "Job Application Approved!",
                "body": f"<p>Congrats! Your application for the job {data.get('job_title')} has been accepted by the recruiter from {data.get('manpower')}.</p>",
                "notification_event": "Application_Approved",
                "extra_data": {"id": data.get("job_id")},
            }
            users_to_send = User.objects.filter(id=data.get("applicant_id"))

        # Notification for Job application rejection (specific user)
        elif event == "reject_application":
            """
            {
                "job_title": application.job.title,
                "manpower": application.job.created_by.company.name,
                "applicant_id" : 1
            }
            """
            notification_data = {
                "heading": "Job Application Rejected!",
                "body": f"<p>Sorry! Your application for the job {data.get('job_title')} has been rejected by the recruiter from {data.get('manpower')}.</p>",
                "notification_event": "Application_Rejected",
            }
            users_to_send = User.objects.filter(id=data.get("applicant_id"))

        # TODO: Notification for InterviewSechedule (specific user)
        elif event == "interview_schedule":

            notification_data = {
                "heading": "Interview Scheduled!",
                "body": f"<p>Your {data.get('interview_type')} interview for the application id {data.get('application_id')} for the job {data.get('job_title')} has been scheduled at {data.get('interview_time')} on {data.get('interview_date')} by the recruiter from {data.get('manpower')}.</p>",
                "notification_event": "Interview_Scheduled",
            }
            users_to_send = User.objects.filter(id=data.get("interview_id"))

        # TODO: Notification for Interview date modification (specific user)
        elif event == "change_schedule":

            notification_data = {
                "heading": "Interview Schedule Changed!",
                "body": f"<p>Your {data.get('interview_type')} interview for the application id {data.get('application_id')} for the job {data.get('job_title')} has been re-scheduled to {data.get('new_interview_date')} at {data.get('new_interview_time')}.</p>",
                "notification_event": "Interview_Date_Modification",
            }
            users_to_send = User.objects.filter(id=data.get("interview_id"))
        # TODO: Notification for selection in interview

        # TODO: Notification for rejection in interview

        cls.perform_create(notification_data, users_to_send)
        

        