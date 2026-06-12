import urllib.request
from urllib.parse import urlparse

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Q
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from versatileimagefield.serializers import VersatileImageFieldSerializer

from adapters import Email
from adapters.messaging.sms import SMS
from apps.job.models import Notification

# from apps.job.serializers import SkillSerializer
from core.libs.images import ImageKeySerializer
from core.libs.serializers import CustomModelSerializer

from .models import (
    CV,
    OTP,
    Certificate,
    Education,
    Experience,
    FcmToken,
    Invitation,
    Language,
    Other,
    Setting,
    User,
    UserData,
    VerificationId,
    Visitor,
)


class UserCreateSerializer(CustomModelSerializer):

    def validate_password(self, password):
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long.")
        return password

    def create(self, validated_data):
        """TODO: Refactor for google signup. Extra fields on register
        dp_url, google_token"""
        request = self.context["request"]
        password = validated_data.pop("password")
        otp_via = request.query_params.get("option")
        google_token = request.data.get("google_token", None)
        user = self.Meta.model(**validated_data)
        user.set_password(password)
        if google_token:
            dp_url = request.data.get("dp_url")
            basename = urlparse(dp_url).path.split("/")[-1]
            tmpfile, _ = urllib.request.urlretrieve(dp_url)
            user.profile_picture = SimpleUploadedFile(
                basename, open(tmpfile, "rb").read()
            )
        user.save()
        if settings.VALIDATE_OTP:
            otp = OTP.create(user.id, "Registration")
            if not settings.DEBUG:
                if otp_via == "email":
                    mail = Email()
                    mail_data = {
                        "subject": "Registration OTP",
                        "message": f"Your otp is {otp.otp}. Please use it to verify your registration.",
                        "to": [user.email],
                    }
                    try:
                        mail.send(mail_data)
                    except:
                        print("An error occured while sending email.")

                else:
                    # TODO make this condition if otp_via=phone
                    sms_message = (
                        f"Your registration otp for nagarik rojgar is {otp.otp}."
                    )
                    sms = SMS([user.phone_number], sms_message)
                    try:
                        sms.send()
                    except Exception as e:
                        print("An error occured while sending sms.\n")
        return user

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "password",
            "username",
            "country_code",
            "phone_number",
            "user_type",
            "otp_verified",
            # "profile_picture",
        ]
        extra_kwargs = {
            "password": {"write_only": True},
            "username": {"required": False, "allow_blank": True, "allow_null": True},
            "id": {"read_only": True},
            "otp_verified": {"read_only": True},
            # "profile_picture": {"read_only": True},
            # "dp_url": {"read_only": True}
            # "google_token": {"read_only": True},
        }


class ExperienceSerializer(CustomModelSerializer):
    class Meta:
        model = Experience
        fields = "__all__"
        read_only_fields = ["user"]


class EducationSerializer(CustomModelSerializer):

    def to_internal_value(self, data):
        import copy

        # import ipdb; ipdb.set_trace()

        copied_data = copy.deepcopy(data)
        if type(copied_data.get("university_certificate")) == str:
            copied_data.pop("university_certificate")
        return super().to_internal_value(copied_data)

    class Meta:
        model = Education
        fields = [
            "id",
            "course_name",
            "start_date",
            "end_date",
            "institution_name",
            "university_certificate",
            "currently_running",
            "is_verified",
            "user",
            "visitor",
        ]
        read_only_fields = ["user"]

    def create(self, validated_data):
        return super().create(validated_data)


class VerificationIdSerializer(CustomModelSerializer):
    scanned_file = serializers.FileField(required=False)

    def to_internal_value(self, data):
        from copy import deepcopy

        copied_data = deepcopy(data)
        if type(copied_data["scanned_file"]) == str:
            copied_data.pop("scanned_file")
        return super().to_internal_value(copied_data)

    class Meta:
        model = VerificationId
        fields = "__all__"
        read_only_fields = ["user"]

    def create(self, validated_data):
        # import ipdb; ipdb.set_trace()
        user = self.context["request"].user
        validated_data["user"] = user
        instance = super().create(validated_data)
        instance.approval_status = "Verifying"
        instance.save()
        return instance

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        instance.approval_status = "Verifying"
        instance.save()
        return instance

    def save(self, **kwargs):
        return super().save(**kwargs)


class UserUpdateSerializer(CustomModelSerializer):
    class Meta:
        model = User
        model = Notification
        fields = [
            "email",
            "phone_number",
            "full_name",
            "nationality",
            "profile_picture",
        ]

    def update(self, instance, validated_data):
        instance.full_name = validated_data.get("full_name", instance.full_name)
        instance.email = validated_data.get("email", instance.email)
        instance.phone_number = validated_data.get(
            "phone_number", instance.phone_number
        )
        instance.profile_picture = validated_data.get(
            "profile_picture", instance.profile_picture
        )
        instance.nationality = validated_data.get("nationality", instance.nationality)
        instance.save()
        return instance


class CertificateSerializer(CustomModelSerializer):
    class Meta:
        model = Certificate
        # fields = "__all__"
        exclude = ["user"]

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class UserSerializer(CustomModelSerializer):
    class Meta:
        model = User
        exclude = ["password"]


class UserListSerializer(CustomModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "full_name",
            "phone_number",
            "email",
            "last_job_posted",
        ]


class UserProfileSerializer(CustomModelSerializer):
    profile_picture = ImageKeySerializer("small")
    educations = EducationSerializer(many=True)
    experiences = ExperienceSerializer(many=True)
    verification_id = VerificationIdSerializer()
    skills = serializers.SerializerMethodField()
    certificates = CertificateSerializer(many=True)

    def get_skills(self, instance):
        return instance.skills.values_list("name", flat=True)

    class Meta:
        model = User
        fields = [
            "username",
            "full_name",
            "profile_picture",
            "email",
            "gender",
            "country",
            "home_address",
            "phone_number",
            "nationality",
            "date_of_birth",
            "cv",
            "educations",
            "experiences",
            "verification_id",
            "introduction_video",
            "applications_count",
            "interview_invites_count",
            "interviews_completed_count",
            "job_offers_count",
            "jobs_accepted_count",
            "skills",
            "certificates",
            "approval_status",
            "introduction_video",
        ]

    def to_representation(self, instance):
        res = super().to_representation(instance)
        if res["verification_id"] == "":
            res["verification_id"] = None
        if res["skills"] == "":
            res["skills"] = []
        return res


class UserBasicInfoSerializer(CustomModelSerializer):
    class Meta:
        model = User
        fields = [
            "full_name",
            "email",
            "phone_number",
            "date_of_birth",
            "gender",
            "nationality",
            "country",
            "home_address",
            "profile_picture",
        ]


class UserCVSerializer(CustomModelSerializer):
    class Meta:
        model = User
        fields = ["cv"]


class UserProfilePictureSerializer(CustomModelSerializer):
    class Meta:
        model = User
        fields = ["profile_picture"]


class UserVideoSerializer(CustomModelSerializer):
    class Meta:
        model = User
        fields = ["introduction_video"]


class UserDataSerializer(CustomModelSerializer):
    class Meta:
        model = UserData
        fields = "__all__"

    def create(self, validated_data):
        phone_number = validated_data.get("phone_number")

        if UserData.objects.filter(phone_number=phone_number).exists():
            raise ValidationError(
                {"detail": "A user with this phone number already exists"}
            )

        return UserData.objects.create(**validated_data)


class FcmTokenSerializer(CustomModelSerializer):
    class Meta:
        model = FcmToken
        fields = ["token"]


class OtherSerializer(CustomModelSerializer):
    class Meta:
        model = Other
        fields = "__all__"


class LanguageSerializer(CustomModelSerializer):
    class Meta:
        model = Language
        fields = ["id", "name"]


class CVSerializer(CustomModelSerializer):
    photo = ImageKeySerializer("small")

    class Meta:
        model = CV
        fields = "__all__"
        read_only_fields = ["user"]


class CVEducationSerializer(CustomModelSerializer):
    class Meta:
        model = Education
        fields = [
            "course_name",
            "start_date",
            "end_date",
            "institution_name",
            "currently_running",
        ]


class CVExperienceSerializer(CustomModelSerializer):
    class Meta:
        model = Experience
        fields = [
            "position_name",
            "started_date",
            "ended_date",
            "company_name",
            "email_or_phone_number",
        ]


class SettingSerializer(CustomModelSerializer):
    class Meta:
        model = Setting
        exclude = ["id", "user"]


class VisitorListSerializer(CustomModelSerializer):
    class Meta:
        model = Visitor
        fields = ["id", "email", "full_name", "phone_number"]


class VisitorSerializer(CustomModelSerializer):

    class Meta:
        model = Visitor
        fields = [
            "full_name",
            "profile_picture",
            "email",
            "gender",
            "country",
            "home_address",
            "phone_number",
            "nationality",
            "date_of_birth",
            "visited_manpower",
        ]
        
    def validate_email(self, value):
        if self.instance:
            if User.objects.filter(email=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("A user with this email already exists")
        else:
            if User.objects.filter(email=value).exists():
                raise serializers.ValidationError("A user with this email already exists")
        return value

    def validate_phone_number(self, value):
        if self.instance:
            if User.objects.filter(phone_number=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("A user with this phone number already exists")
        else:
            if User.objects.filter(phone_number=value).exists():
                raise serializers.ValidationError("A user with this phone number already exists")
        return value
    
        
    def to_internal_value(self, data):
        from copy import deepcopy

        copied_data = deepcopy(data)
        if type(copied_data["profile_picture"]) == str:
            copied_data.pop("profile_picture")
        return super().to_internal_value(copied_data)


    def create(self, validated_data):
        user = self.context["request"].user
        return Visitor.objects.create(**validated_data, visited_manpower=user.company)


class VisitorDetailSerializer(CustomModelSerializer):
    visitor_educations = EducationSerializer(many=True)
    visitor_experiences = ExperienceSerializer(many=True)
    visitor_verification_id = VerificationIdSerializer()
    skills = serializers.SerializerMethodField()
    languages = serializers.SerializerMethodField()
    # certificates = CertificateSerializer(many=True)

    def get_skills(self, instance):
        return instance.skills.values_list("name", flat=True)

    def get_languages(self, instance):
        return instance.languages.values_list("name", flat=True)

    class Meta:
        model = Visitor
        fields = [
            "full_name",
            "profile_picture",
            "email",
            "gender",
            "country",
            "home_address",
            "phone_number",
            "nationality",
            "date_of_birth",
            "visitor_educations",
            "visitor_experiences",
            "visitor_verification_id",
            "introduction_video",
            "skills",
            "languages",
            "cv",
            "professional_summary",
            "other_documents"
            # "certificates"
        ]

    def to_representation(self, instance):
        res = super().to_representation(instance)
        if res["visitor_verification_id"] == "":
            res["visitor_verification_id"] = None
        if res["skills"] == "":
            res["skills"] = []
        if res["languages"] == "":
            res["languages"] = []
        return res


class VisitorVerificationIdSerializer(CustomModelSerializer):
    scanned_file = serializers.FileField(required=False)

    def to_internal_value(self, data):
        from copy import deepcopy

        copied_data = deepcopy(data)
        if type(copied_data["scanned_file"]) == str:
            copied_data.pop("scanned_file")
        return super().to_internal_value(copied_data)

    class Meta:
        model = VerificationId
        fields = [
            "id",
            "passport_number",
            "date_of_birth",
            "father_name",
            "issued_date",
            "expiry_date",
            "scanned_file",
            "is_valid",
        ]

class VisitorVideoSerializer(CustomModelSerializer):
    class Meta:
        model = Visitor
        fields = ["introduction_video"]


class VisitorCVSerializer(CustomModelSerializer):
    class Meta:
        model = Visitor
        fields = ["cv"]
        
class VisitorOtherDocumentsSerializer(CustomModelSerializer):
    class Meta:
        model = Visitor
        fields = ["other_documents"]
        
class VisitorProfilePictureSerializer(CustomModelSerializer):
    class Meta:
        model = Visitor
        fields = ["profile_picture"]

class InvitationSerializer(CustomModelSerializer):
    class  Meta:
        model =  Invitation
        fields = ['email', 'full_name', 'can_manage_jobs', 'can_manage_applicants', 'can_edit_company', 'can_manage_recruiters', 'can_manage_visitors']
        
    