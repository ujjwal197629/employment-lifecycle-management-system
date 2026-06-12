from django.utils import timezone
from django.conf import settings
from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from rest_framework import mixins, serializers, status, viewsets, views
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet, ModelViewSet
from adapters.messaging.sms import SMS
from apps.adminapi.custom_permissions import IsRecruiter
from apps.adminapi.models import Interview
from apps.job.constants import APPLICATION_STAGES
from core.libs.permission import IsAdminOrRecruiter
from core.libs.utils import (
    decrypt_data,
    generate_pdf_from_cv,
    log_activity,
    validate_password,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.exceptions import APIException
import requests

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from adapters import Email
from adapters.google.login import GoogleLoginFlowService
from apps.adminapi.serializers import (
    CompanyUpdateSerializer,
    CompanyVerificationSerializer,
)
from apps.job.models import ApplicationStage, Company, JobApplication, Skill
from apps.job.serializers import CompanySerializer, JobListSerializer
from apps.users.models import (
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
    UserPermissions,
    VerificationId,
    Language,
    Certificate,
    Other,
    CV,
    Visitor,
)
from apps.users.serializers import (
    CVEducationSerializer,
    CVExperienceSerializer,
    CertificateSerializer,
    EducationSerializer,
    ExperienceSerializer,
    FcmTokenSerializer,
    InvitationSerializer,
    SettingSerializer,
    UserBasicInfoSerializer,
    UserCVSerializer,
    UserCreateSerializer,
    UserDataSerializer,
    UserListSerializer,
    UserProfilePictureSerializer,
    UserProfileSerializer,
    UserSerializer,
    UserUpdateSerializer,
    UserVideoSerializer,
    VerificationIdSerializer,
    CVSerializer,
    VisitorCVSerializer,
    VisitorDetailSerializer,
    VisitorListSerializer,
    VisitorOtherDocumentsSerializer,
    VisitorProfilePictureSerializer,
    VisitorSerializer,
    VisitorVerificationIdSerializer,
    VisitorVideoSerializer,
)
from apps.applications.serializers import (
    MedicalSerializer,
    ShramSerializer,
    PoliceReportSerializer,
    InterviewStageListSerializer,
    OrientationSerializer,
    TicketSerializer,
)
from core.libs.viewsets import CustomModelViewSet
from .utils import (
    invite_candidate,
    send_invitation_email,
    generate_new_invitation_token,
)

STAGE_SERIALIZERS = {
    "Medical": MedicalSerializer,
    "Shram": ShramSerializer,
    "PoliceReport": PoliceReportSerializer,
    "Interview": InterviewStageListSerializer,
    "Orientation": OrientationSerializer,
    "Ticket": TicketSerializer,
}


def get_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def get_response(user_res, tokens):
    user_res["access"] = tokens["access"]
    user_res["refresh"] = tokens["refresh"]
    return user_res


class UserCreateViewSet(CreateModelMixin, GenericViewSet):
    queryset = User.objects.all()
    serializer_class = UserCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        email = request.data["email"]
        users = User.objects.filter(email=email)
        if users.exists() and not users[0].otp_verified:
            user = users[0]
            user.delete()
        return super().create(request, *args, **kwargs)

    @action(detail=False, methods=["POST"], url_path="validate-otp")
    def validate_otp(self, request):
        # TODO might not be needed, N+1 problem may be
        user = User.objects.get(id=request.data["id"])
        otp = user.otps.first()
        if otp.is_used:
            return Response({"detail": "Otp already used."}, status=400)
        if otp.is_expired:
            return Response({"detail": "Otp expired."}, status=400)
        if not request.data["otp"] == otp.otp:
            return Response({"detail": "Invalid otp."}, status=400)
        if otp.otp_type == "Registration":
            # TODO this too may be n+1 problem, also looking like select_related
            user.otp_verified = True
            user.is_active = True
            user.login_count += 1
            tokens = get_tokens(user)
            res = get_response(user.get_login_response(), tokens)
        elif otp.otp_type == "Password Reset":
            res = {"otp_id": otp.id}
        user.save()
        otp.is_used = True
        otp.save()
        # TODO: send email/message to user
        return Response(res, status=200)

    @action(detail=False, methods=["POST"], url_path="login")
    def login(self, request):
        req_data = request.data
        try:
            # TODO (N+!)?
            user = User.objects.get(
                **{settings.USERNAME_FIELD: req_data[settings.USERNAME_FIELD]}
            )
            # TODO similar to other try below
            user = User.objects.get(email=req_data.get("email"))
        except User.DoesNotExist:
            return Response({"detail": "Incorrect username or password."}, status=400)
        if user.is_deleted:
            return Response(
                {
                    "detail": "Your account is frozen. Contact the administrator to acivate it."
                },
                status=400,
            )
        if not user.otp_verified and not settings.DEBUG:
            otp = OTP.create(user.id, "Registration")
            mail = Email()
            mail_data = {
                "subject": f"Registration OTP",
                "message": f"Your otp is {otp.otp}.",
                "to": [user.email],
            }
            mail.send(mail_data)
            return Response(user.get_login_response(), status=420)
        match = user.check_password(req_data["password"])
        if not match:
            return Response({"detail": "Incorrect username or password"}, status=400)
        user.login_count += 1
        user.save()
        tokens = get_tokens(user)
        login_res = get_response(user.get_login_response(), tokens)
        return Response(
            login_res,
            status=200,
        )

    @action(detail=False, methods=["POST"], url_path="generate-otp")
    def generate_otp(self, request):
        req_data = request.data
        id_type = "email"
        otp_via = request.query_params.get("option")
        if req_data.get("email"):
            try:
                user = User.objects.get(email=request.data["email"])
            except User.DoesNotExist:
                return Response({"detail": "Email not registered."}, status=400)
        elif req_data.get("phone"):
            try:
                # perhaps we can write values_list or select_related for the phone or email
                user = User.objects.get(phone_number=request.data["phone"])
                id_type = "phone"
            except User.DoesNotExist:
                return Response({"detail": "Phone number not registered."}, status=400)
        elif req_data.get(
            "id"
        ):  # TODO first fetched id, then data from that id, then type assign
            try:
                user = User.objects.get(id=req_data["id"])
                id_type = "id"
            except User.DoesNotExist:
                return Response({"detail": "User does not exist."}, status=400)

        otp = OTP.create(user.id, req_data["otp_type"])
        if not settings.DEBUG:
            if otp_via == "email":
                mail = Email()
                mail_data = {
                    "subject": f"{otp.otp_type} OTP",
                    "message": f"Your otp is {otp.otp}.",
                    "to": [user.email],
                }
                try:
                    mail.send(mail_data)
                except Exception:
                    print("An error occured when sending email.\n")
            else:
                # TODO make this condition if otp_via == "phone"
                sms_message = f"Your registration otp for nagarik rojgar is {otp.otp}."
                sms = SMS([user.phone_number], sms_message)
                try:
                    sms.send()
                except Exception as e:
                    print("An error occured while sending sms.\n")
        return Response(
            {"message": "OTP sent successfully.", "id": user.id}, status=200
        )

    @action(detail=False, methods=["POST"], url_path="request-password-reset")
    def request_password_reset(self, request):
        id_type = "email"
        otp_via = request.query_params.get("option")
        if otp_via == "email":
            try:
                # TODO similar for email 2 times more
                user = User.objects.get(email=request.data.get("email"))
                otp = OTP.create(user.id, "Password Reset")
            except User.DoesNotExist:
                return Response({"detail": "Email not registered."}, status=400)
            if not settings.DEBUG:
                mail = Email()
                mail_data = {
                    "subject": "Password Reset OTP",
                    "message": f"Your otp is {otp.otp}. Please use it to verify your registration.",
                    "to": [user.email],
                }
                try:
                    mail.send(mail_data)
                except Exception:
                    print("An error occured when sending email.\n")

        elif otp_via == "phone" or None:
            try:
                # TODO similar to the phone above
                user = User.objects.get(phone_number=request.data.get("phone"))
                otp = OTP.create(user.id, "Password Reset")
            except User.DoesNotExist:
                return Response({"detail": "Phone not registered."}, status=400)
            if not settings.DEBUG:
                sms_message = f"Your registration otp for nagarik rojgar is {otp.otp}."
                sms = SMS([user.phone_number], sms_message)
                try:
                    sms.send()
                except Exception as e:
                    print("An error occured while sending sms.\n")

        return Response({"user_id": user.id}, status=200)

    @action(detail=False, methods=["POST"], url_path="reset-password")
    def reset_password(self, request):
        # user = self.get_object()+
        # TODO first fteched id and then for that id, otp, values or select_related, ud and password fetched first
        otp_id = request.data.get("otp_id")
        otp = OTP.objects.get(id=otp_id)
        if not (otp.is_used and otp.otp_type == "Password Reset"):
            return Response({"detail": "OTP error."}, status=400)
        password = request.data.get("password")
        user = otp.user
        # TODO: Password Validation
        user.set_password(password)
        user.save()
        # TODO: send mail to the user
        # mail_data = {
        #     "subject": "Password Successfully Reset",
        #     "message": f"Your password was successfully reset.",
        #     "to": [user.email],
        # }
        # mail = Email()
        # mail.send(mail_data)
        tokens = get_tokens(user)
        login_res = get_response(user.get_login_response(), tokens)
        return Response(login_res, status=200)


class UserViewSet(ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "list":
            return UserListSerializer
        if self.action in ["detail", "me"]:
            return UserProfileSerializer
        if self.action == "update_basic_info":
            return UserBasicInfoSerializer
        if self.action == "partial_update":
            return UserUpdateSerializer
        if self.action == "company_details":
            return CompanySerializer
        return super().get_serializer_class()

    def partial_update(self, request, *args, **kwargs):
        if not self.get_object() == request.user:
            return Response(
                {"detail": "You are forbidden to perform this action."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().partial_update(request, *args, **kwargs)

    @action(detail=False, methods=["GET"])
    def me(self, request, *args, **kwargs):
        # import ipdb; ipdb.set_trace()
        user = request.user
        serializer = self.get_serializer(user)
        return Response(serializer.data)

    @action(detail=False, methods=["POST"], url_path="change-password")
    def change_password(self, request, *args, **kwargs):
        user = request.user
        # import ipdb; ipdb.set_trace()
        if not user.allow_password_change:
            return Response(
                {
                    "message": f"You have recently changed your password. Please try again after {user.password_change_available_date}."
                },
                status=400,
            )
        # flag = user.allow_password_change
        if not user.check_password(request.data.get("old_password")):
            return Response({"detail": "Incorrect old password."}, status=400)
        if not validate_password(request.data.get("new_password")):
            return Response(
                {
                    "detail": "Password does not match the required criteria. Password should be at least 8 characters long and contain at least one uppercase letter, one lowercase letter, and one digit."
                },
                status=400,
            )
        user.set_password(request.data.get("new_password"))
        user.save()
        return Response({"detail": "Password changed successfully."}, status=200)

    @action(detail=False, methods=["POST"], url_path="update-basic-info")
    def update_basic_info(self, request, *args, **kwargs):
        """{
            "full_name": "",
            "email": "",
            "phone_number": "",
            "date_of_birth": "",
            "gender": "",
            "nationality": "",
            "country": "",
            "home_address": ""
        }"""
        user = request.user
        import copy

        req_data = copy.deepcopy(request.data)
        if type(req_data.get("profile_picture")) == str:
            req_data.pop("profile_picture")
        if (
            User.objects.filter(phone_number=req_data.get("phone_number"))
            .exclude(id=user.id)
            .exists()
            or User.objects.filter(email=req_data.get("email"))
            .exclude(id=user.id)
            .exists()
        ):
            return Response(
                {"detail": "User with this phone number or email already exists"},
                status=400,
            )
        for k, v in req_data.items():
            if getattr(user, k) == v:
                continue
            setattr(user, k, v)
        user.save()
        return Response(self.get_serializer(user).data)

    @action(detail=False, methods=["POST"], url_path="professional-summary")
    def professional_summary(self, request, *args, **kwargs):
        # TODO like N+1 problem because first user is fetched and then professional_summary for each
        user = self.request.user
        user.professional_summary = request.data.get("professional_summary")
        user.save()
        return Response(status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["POST"], url_path="skills")
    def add_skills(self, request, *args, **kwargs):
        # TODO  user rquested and skills fetched from requested data
        user = self.request.user
        skills_data = request.data.get("skills")
        with transaction.atomic():
            user.skills.clear()
            for skill_name in skills_data:
                skill, created = Skill.objects.get_or_create(name=skill_name)
                user.skills.add(skill)
        return Response(
            [x.name for x in user.skills.all()], status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=["POST"], url_path="languages")
    def add_languages(self, request, *args, **kwargs):
        # TODO same case as above
        user = self.request.user
        languages_data = request.data.get("languages")
        with transaction.atomic():
            user.languages.clear()
            for language_name in languages_data:
                # again language craeted
                language, created = Language.objects.get_or_create(name=language_name)
                user.languages.add(language)
        return Response(status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["POST"], url_path="certificates")
    def add_certificates(self, request, *args, **kwargs):
        user = self.request.user
        certificates_data = request.data.get("certificate")

        certificate, created = Certificate.objects.get_or_create(
            user=user,
            title=certificate["title"],
            received_date=certificate["received_date"],
            institution_name=certificate["institution_name"],
        )
        return Response(status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["POST"], url_path="others")
    def others(self, request, *args, **kwargs):
        # TODO long lines
        user = self.request.user
        others_data = request.data.get("others")
        other, created = Other.objects.get_or_create(
            user=user, title=other["title"], description=other["description"]
        )
        return Response(status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["POST"], url_path="change-profile-picture")
    def change_profile_picture(self, request, *args, **kwargs):
        file = request.data.get("profile_picture")
        user = request.user
        user.profile_picture = file
        user.save()
        serializer = UserProfilePictureSerializer(
            user, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    @action(detail=False, methods=["POST"], url_path="introduction-video")
    def introduction_video(self, request, *args, **kwargs):
        introduction_video = request.data.get("introduction_video")
        user = request.user
        user.introduction_video = introduction_video
        user.save()
        serializer = UserVideoSerializer(user, context=self.get_serializer_context())
        return Response(serializer.data)

    @action(detail=False, methods=["GET", "PATCH"], url_path="company-details")
    def company_details(self, request, *args, **kwargs):
        # import ipdb; ipdb.set_trace()
        user = request.user
        if user.user_type != "Recruiter":
            raise APIException(
                detail="You are not authorized to access this endpoint.", code=405
            )
        company = user.company
        if company is None:
            raise APIException(detail="No company found.", code=404)
        if request.method == "GET":
            serializer = self.get_serializer(company)
            res = serializer.data
            # import ipdb; ipdb.set_trace()
            jobs = company.jobs.order_by("-created_at")[:6]
            jobs_data = JobListSerializer(
                jobs, many=True, context={"request": request}
            ).data
            res["recent_jobs"] = jobs_data
            return Response(res)
        elif request.method == "PATCH":
            serializer = CompanyUpdateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.update(company, serializer.validated_data)
            return Response({"detail": "Successfully updated"})

    @action(detail=False, methods=["GET"], url_path="company-update-data")
    def company_update_data(self, request, *args, **kwargs):
        company = request.user.company
        data = CompanyUpdateSerializer(company).data
        return Response(data)

    @action(detail=False, methods=["GET", "POST"], url_path="verify-company")
    def verify_company(self, request, *args, **kwargs):
        user = request.user
        if user.user_type != "Recruiter":
            raise APIException(
                detail="You are not authorized to access this endpoint.", code=405
            )
        company = user.company
        if company is None:
            raise APIException(detail="No company found.", code=404)

        if request.method == "GET":
            serializer = CompanyVerificationSerializer(
                company, context={"request": request}
            )
            return Response(serializer.data)
        if request.method == "POST":
            serializer = CompanyVerificationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.update(company, serializer.validated_data)
            return Response({"detail": "Successfully updated"})

    @action(detail=False, methods=["GET", "PATCH"])
    def setting(self, request, *args, **kwargs):
        user = request.user
        settings = Setting.objects.filter(user=user)
        if settings.exists():
            setting = settings.first()
        else:
            setting = Setting.objects.create(user=user)

        if request.method == "GET":
            serializer = SettingSerializer(setting, context={"request": request})
            return Response(serializer.data)
        elif request.method == "PATCH":
            serializer = SettingSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.update(setting, serializer.validated_data)
            return Response(serializer.data)

    @action(detail=False, url_path="check-password")
    def check_password(self, request, *args, **kwargs):
        encrypted_password = request.query_params.get("password")
        decrypted_password = decrypt_data(encrypted_password)
        res = request.user.check_password(decrypted_password)
        if res:
            return Response({"message": "Ok"})
        return Response({"message": "Incorrect Password"}, status=400)

    @action(detail=False, methods=["POST"], url_path="delete-account")
    def delete_account(self, request, *args, **kwargs):
        user = request.user
        if not user.check_password(decrypt_data(request.data.get("password"))):
            return Response({"detail": "Incorrect password."}, status=400)
        if request.data.get("type") == "temporary":
            user.soft_delete()
        elif request.data.get("type") == "permanent":
            user.hard_delete()
        return Response({"detail": "Account deleted successfully."}, status=200)

    @action(
        detail=False,
        methods=["POST"],
        permission_classes=[IsAdminOrRecruiter],
        url_path="invitation",
    )
    def send_invitation(self, request, *args, **kwargs):
        application = JobApplication.objects.get(id=request.data.get("candidate_id"))
        user = application.applicant
        invite_candidate(user, request)
        log_activity(
            user=self.request.user,
            action="Invited candidate to job",
            model_name="JobApplication",
            object_id=application.id,
            description=f"{request.user.username} send  invitation to {user.username}",
        )
        return Response("Invitation sent to the user", status=200)

    @action(
        detail=True,
        methods=["POST"],
        permission_classes=[AllowAny],
        url_path="accept-invitation",
    )
    def accept_invitation(self, request, pk=None):
        password = request.data.get("password")
        if not password:
            return Response({"detail": "Password is required."}, status=400)
        user = self.get_object()
        user.set_password(password)
        otp = OTP.create(user.id, "Registration")
        user.otp_verified = True
        user.is_active = True
        user.login_count += 1
        tokens = get_tokens(user)
        res = get_response(user.get_login_response(), tokens)
        user.save()
        otp.is_used = True
        otp.save()
        return Response(res, status=200)

    @action(detail=False, methods=["GET"], url_path="application-status")
    def application_status(self, request, *args, **kwargs):
        user = request.user
        application = JobApplication.objects.filter(applicant=user).first()
        if not application:
            return Response(
                {"detail": "No application found for the user."}, status=400
            )
        current_stage = application.status
        if current_stage == "Completed":
            return Response({"message": "All stages have been completed."}, status=200)
        if current_stage == "PoliceReport":
            current_stage_instance = application.police_report
        elif current_stage == "Medical":
            current_stage_instance = application.medical
        elif current_stage == "Shram":
            current_stage_instance = application.shram
        elif current_stage == "Interview":
            current_stage_instance = application.interview
        elif current_stage == "Orientation":
            current_stage_instance = application.orientation
        elif current_stage == "Ticket":
            current_stage_instance = application.ticket
        serializer_class = STAGE_SERIALIZERS.get(current_stage)
        if serializer_class:
            serializer = serializer_class(current_stage_instance)
            stage_data = serializer.data
            return Response(stage_data, status=200)

        return Response(
            {"detail": f"Serializer not found for the stage '{current_stage}'."},
            status=400,
        )


class GoogleLoginRedirectApi(APIView):
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        google_login_flow = GoogleLoginFlowService()

        authorization_url, state = google_login_flow.get_authorization_url()

        request.session["google_oauth2_state"] = state

        return redirect(authorization_url)


class GoogleLoginApi(APIView):
    permission_classes = [AllowAny]

    class InputSerializer(serializers.Serializer):
        code = serializers.CharField(required=False)
        error = serializers.CharField(required=False)
        state = serializers.CharField(required=False)

    def get(self, request, *args, **kwargs):
        params = request.query_params
        serializer = self.InputSerializer(data=params)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        code = validated_data.get("code")
        error = validated_data.get("error")
        state = validated_data.get("state")

        if error is not None:

            return Response({"error": error}, status=status.HTTP_400_BAD_REQUEST)

        if code is None or state is None:
            return Response(
                {"error": "Code and state are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # session_state = request.session.get("google_oauth2_state")
        # if session_state is None:
        #     return Response(
        #         {"error": "CSRF check failed."}, status=status.HTTP_400_BAD_REQUEST
        #     )

        # del request.session["google_oauth2_state"]

        # if state != session_state:
        #     return Response(
        #         {"error": "CSRF check failed."}, status=status.HTTP_400_BAD_REQUEST
        #     )

        google_login_flow = GoogleLoginFlowService()
        google_tokens = google_login_flow.get_tokens(code=code)

        id_token_decoded = google_tokens.decode_id_token()

        user_email = id_token_decoded["email"]
        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            user_info = google_login_flow.get_user_info(google_tokens=google_tokens)
            user = User.objects.create(
                full_name=user_info.get("name", ""),
                email=user_info.get("email"),
                dp_url=user_info.get("profile_picture", ""),
                otp_verified=True,
                registered_using_google_auth=True,
            )
            # return Response(
            #     {
            #         "error": f"User with email {user_email} is not found. Please register first."
            #     },
            #     status=status.HTTP_404_NOT_FOUND,
            # )

        login(request, user, backend="django.contrib.auth.backends.ModelBackend")

        tokens = get_tokens(user)
        res = user.get_login_response()
        res["access"] = tokens["access"]
        res["refresh"] = tokens["refresh"]

        return Response(res)


class GoogleTokenLogin(APIView):
    def post(self, request, *args, **kwargs):
        google_login_flow = GoogleLoginFlowService()
        google_access_token = request.data.get("access_token")
        # username = request.data.get("username")
        email = request.data.get("email")
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # user_info = google_login_flow.get_user_info(google_tokens=google_tokens)
            user_info = requests.get(
                google_login_flow.GOOGLE_USER_INFO_URL,
                params={"access_token": google_access_token},
            )
            user = User.objects.create(
                full_name=user_info.get("name", ""),
                email=user_info.get("email"),
                dp_url=user_info.get("profile_picture", ""),
                otp_verified=True,
                registered_using_google_auth=True,
            )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        tokens = get_tokens(user)
        res = user.get_login_response()
        res["access"] = tokens["access"]
        res["refresh"] = tokens["refresh"]
        return Response(res)


class ExperienceViewSet(CustomModelViewSet):
    def get_queryset(self):
        return Experience.objects.filter(user=self.request.user)

    serializer_class = ExperienceSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class EducationViewSet(CustomModelViewSet):
    def get_queryset(self):
        return Education.objects.filter(user=self.request.user)

    serializer_class = EducationSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class VerificationIdViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = VerificationId.objects.all()
    serializer_class = VerificationIdSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return VerificationId.objects.filter(user=self.request.user)


class UserDataViewSet(CreateModelMixin, viewsets.GenericViewSet):
    queryset = UserData.objects.all()
    serializer_class = UserDataSerializer


class FcmTokenViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = FcmToken.objects.all()
    serializer_class = FcmTokenSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        return FcmToken.objects.filter(user=self.request.user)

    @action(detail=False, methods=["POST"], url_path="send-notification")
    def send_notification(self, request, *args, **kwargs):
        # title = request.data.get("title")
        title = "Hello"
        # body = request.data.get("body")
        body = """adsfasdfasdf asdf as dfa sdfasd f"""
        tokens = FcmToken.objects.all()
        from adapters.google import FCMMessaging

        messaging = FCMMessaging()
        for token in tokens:
            messaging.send_message(title, body, token.token)
        return Response("Notification sent successfully")


class CVViewSet(ModelViewSet):
    queryset = CV.objects.all()
    serializer_class = CVSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CV.objects.filter(user=self.request.user)

    def save_pdf_for_cv(self, cv):
        from django.core.files.base import ContentFile

        pdf = generate_pdf_from_cv(cv)
        filename = f"{cv.user.username}.pdf"
        cv.user.cv.save(filename, ContentFile(pdf))

    def create(self, request, *args, **kwargs):
        user = request.user
        try:
            cv = user.user_cv
        except CV.DoesNotExist:
            cv = CV.objects.create(user=user)
        for k, v in request.data.items():
            setattr(cv, k, v)
        cv.save()
        self.save_pdf_for_cv(cv)
        serializer = UserCVSerializer(cv.user, context={"request": request})
        return Response(serializer.data)

    @action(detail=False, methods=["GET"])
    def data(self, request, *args, **kwargs):
        user = request.user
        profile_educations = CVEducationSerializer(
            user.educations.all(), many=True
        ).data
        profile_experiences = CVExperienceSerializer(
            user.experiences.all(), many=True
        ).data
        profile_basic_data = UserBasicInfoSerializer(
            user, context={"request": request}
        ).data
        profile_skills = user.skills.values_list("name", flat=True)
        profile_certificates = user.certificates.values(
            "certificate_title", "received_date", "institution_name"
        )
        # if len()
        res = {}

        try:
            cv = user.user_cv
        except CV.DoesNotExist:
            cv = CV.objects.create(user=user)

        res["user_info"] = cv.user_info if len(cv.user_info) else profile_basic_data
        cv_educations = cv.educations
        cv_experiences = cv.experiences
        cv_skills = cv.skills
        cv_certificates = cv.certificates

        res_educations = [x for x in profile_educations]
        res_experiences = [x for x in profile_experiences]
        res_certificates = [x for x in profile_certificates]
        res_skills = [x for x in profile_skills]

        existing_education_names = [x["course_name"] for x in res_educations]
        existing_experience_names = [x["position_name"] for x in res_experiences]
        existing_certificate_titles = [x["certificate_title"] for x in res_certificates]

        for item in cv_educations:
            if item["course_name"] not in existing_education_names:
                res_educations.append(item)

        for item in cv_experiences:
            if item["position_name"] not in existing_experience_names:
                res_experiences.append(item)

        for item in cv_certificates:
            if item["certificate_title"] not in existing_certificate_titles:
                res_certificates.append(item)

        for item in cv_skills:
            if item not in res_skills:
                res_skills.append(item)

        res["educations"] = res_educations
        res["experiences"] = res_experiences
        res["professional_summary"] = cv.professional_summary or ""
        res["skills"] = res_skills
        res["languages"] = cv.languages or []
        res["certificates"] = res_certificates
        res["others"] = cv.others or []
        return Response(res)


class CertificateViewSet(ModelViewSet):
    queryset = Certificate.objects.all()
    serializer_class = CertificateSerializer

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class VisitorViewSet(CustomModelViewSet):
    queryset = Visitor.objects.all()
    serializer_class = VisitorSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]

    def get_queryset(self):
        return Visitor.objects.filter(
            visited_manpower=self.request.user.company
        ).order_by("-created_at")

    def get_serializer_class(self):
        if self.action == "update_education":
            return EducationSerializer
        if self.action == "update_experience":
            return ExperienceSerializer
        if self.action == "update_verification_id":
            return VerificationIdSerializer
        if self.action in ["create", "update", "partial_update"]:
            return VisitorSerializer
        if self.action in ["retrieve"]:
            return VisitorDetailSerializer
        return VisitorListSerializer

    def perform_create(self, serializer):
        visitor = serializer.save()
        log_activity(
            user=self.request.user,
            action="Added visitor",
            model_name="Visitor",
            object_id=visitor.id,
            description=f"{self.request.user.username} added new visitor {visitor.full_name}",
        )

    def perform_update(self, serializer):
        visitor = serializer.save()
        log_activity(
            user=self.request.user,
            action="Updated visitor",
            model_name="Visitor",
            object_id=visitor.id,
            description=f"{self.request.user.username} updated visitor {visitor.full_name}",
        )

    def destroy(self, request, *args, **kwargs):
        visitor = self.get_object()
        log_activity(
            user=self.request.user,
            action="Deleted visitor",
            model_name="Visitor",
            object_id=visitor.id,
            description=f"{self.request.user.username} deleted visitor {visitor.full_name}",
        )
        return super().destroy(request, *args, **kwargs)

    @action(
        detail=True, methods=["POST", "PATCH", "DELETE"], url_path="update-education"
    )
    def update_education(self, request, pk=None):
        visitor = self.get_object()
        if request.method == "POST":
            serializer = EducationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(visitor=visitor)
            log_activity(
                user=request.user,
                action="Added visitor education",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} added new education for visitor {visitor.full_name}",
            )
            return Response(serializer.data, status=201)

        elif request.method == "PATCH":
            education = Education.objects.get(
                id=request.data.get("id"), visitor=visitor
            )
            serializer = EducationSerializer(education, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            log_activity(
                user=request.user,
                action="Updated visitor education",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} updated education for visitor {visitor.full_name}",
            )
            return Response({"detail": "Successfully updated"})

        elif request.method == "DELETE":
            education_id = request.query_params.get("id")
            education = Education.objects.get(id=education_id, visitor=visitor)
            education.delete()
            log_activity(
                user=request.user,
                action="Deleted visitor education",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} deleted education for visitor {visitor.full_name}",
            )
            return Response({"message": "Successfully deleted"}, status=200)

    @action(
        detail=True, methods=["POST", "PATCH", "DELETE"], url_path="update-experience"
    )
    def update_experience(self, request, pk=None):
        visitor = self.get_object()
        if request.method == "POST":
            serializer = ExperienceSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(visitor=visitor)
            log_activity(
                user=request.user,
                action="Added visitor experience",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} added new experience for visitor {visitor.full_name}",
            )
            return Response(serializer.data, status=201)

        elif request.method == "PATCH":
            experience = Experience.objects.get(
                id=request.data.get("id"), visitor=visitor
            )
            serializer = ExperienceSerializer(
                experience, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            log_activity(
                user=request.user,
                action="Updated visitor experience",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} updated experience for visitor {visitor.full_name}",
            )
            return Response({"detail": "Successfully updated"})

        elif request.method == "DELETE":
            experience_id = request.query_params.get("id")
            experience = Experience.objects.get(id=experience_id, visitor=visitor)
            experience.delete()
            log_activity(
                user=request.user,
                action="Deleted visitor experience",
                model_name="Visitor",
                object_id=visitor.id,
                description=f"{request.user.username} deleted experience for visitor {visitor.full_name}",
            )
            return Response({"message": "Successfully deleted"}, status=200)

    @action(
        detail=True,
        methods=["POST", "PATCH", "DELETE"],
        url_path="update-verification-id",
    )
    def update_verification_id(self, request, pk=None):
        visitor = self.get_object()
        if request.method == "POST":
            serializer = VisitorVerificationIdSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(visitor=visitor)
            return Response(serializer.data, status=201)

        elif request.method == "PATCH":
            verification_id = VerificationId.objects.get(
                id=request.data.get("id"), visitor=visitor
            )
            serializer = VisitorVerificationIdSerializer(
                verification_id, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=200)

        elif request.method == "DELETE":
            id = request.query_params.get("id")
            verification_id = VerificationId.objects.get(id=id, visitor=visitor)
            verification_id.delete()
            return Response({"message": "Successfully deleted"}, status=200)

    @action(detail=True, methods=["POST"], url_path="visitor-skills")
    def add_skills(self, request, pk=None):
        visitor = self.get_object()
        skills_data = request.data
        with transaction.atomic():
            visitor.skills.clear()
            for skill_name in skills_data:
                skill, created = Skill.objects.get_or_create(name=skill_name)
                visitor.skills.add(skill)
        return Response(
            [x.name for x in visitor.skills.all()], status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["POST"], url_path="visitor-languages")
    def add_languages(self, request, pk=None):
        visitor = self.get_object()
        languages_data = request.data
        with transaction.atomic():
            visitor.languages.clear()
            for language_name in languages_data:
                language, created = Language.objects.get_or_create(name=language_name)
                visitor.languages.add(language)
        return Response(
            [x.name for x in visitor.languages.all()], status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["PATCH"], url_path="visitor-introduction-video")
    def introduction_video(self, request, pk=None):
        introduction_video = request.data.get("introduction_video")
        visitor = self.get_object()
        visitor.introduction_video = introduction_video
        visitor.save()
        serializer = VisitorVideoSerializer(
            visitor, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    @action(detail=True, methods=["PATCH"], url_path="visitor-cv")
    def upload_cv(self, request, pk=None):
        cv = request.data.get("cv")
        visitor = self.get_object()
        visitor.cv = cv
        visitor.save()
        serializer = VisitorCVSerializer(visitor, context=self.get_serializer_context())
        return Response(serializer.data)

    @action(detail=True, methods=["POST"], url_path="visitor-professional-summary")
    def professional_summary(self, request, pk=None):
        visitor = self.get_object()
        visitor.professional_summary = request.data.get("professional_summary")
        visitor.save()
        return Response(status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["PATCH"], url_path="other-documents")
    def other_documents(self, request, pk=None):
        visitor = self.get_object()
        visitor.other_documents = request.data.get("other_documents")
        visitor.save()
        serializer = VisitorOtherDocumentsSerializer(
            visitor, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    @action(detail=True, methods=["POST"], url_path="change-profile-picture")
    def change_profile_picture(self, request, pk=None):
        profile_picture = request.data.get("profile_picture")
        visitor = self.get_object()
        visitor.profile_picture = profile_picture
        visitor.save()
        serializer = VisitorProfilePictureSerializer(
            visitor, context=self.get_serializer_context()
        )
        return Response(serializer.data)


class InvitationViewSet(CustomModelViewSet):
    queryset = Invitation.objects.all()
    serializer_class = InvitationSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]

    def get_queryset(self):
        return Invitation.objects.filter(inviter=self.request.user)

    def create(self, request, *args, **kwargs):
        email = request.data.get("email")
        if User.objects.filter(email=email).exists():
            return Response(
                {"detail": "A user with this email already exists."}, status=400
            )
            
        can_manage_jobs = request.data.get("can_manage_jobs", False)
        can_manage_applicants = request.data.get("can_manage_applicants", False)
        can_edit_company = request.data.get("can_edit_company", False)
        can_manage_recruiters = request.data.get("can_manage_recruiters", False)
        can_manage_visitors = request.data.get("can_manage_visitors", False)
        
        try:
            existing_invitation = Invitation.objects.get(email=email)
            if existing_invitation.status in ["Pending", "Expired"]:
                existing_invitation.token = generate_new_invitation_token()
                existing_invitation.invited_at = timezone.now()
                existing_invitation.status = "Pending"
                existing_invitation.can_manage_jobs = can_manage_jobs
                existing_invitation.can_manage_applicants = can_manage_applicants
                existing_invitation.can_edit_company = can_edit_company
                existing_invitation.can_manage_recruiters = can_manage_recruiters
                existing_invitation.can_manage_visitors = can_manage_visitors
                existing_invitation.save()
                send_invitation_email(existing_invitation)
                log_activity(
                    user=request.user,
                    action="Updated invitation",
                    model_name="Invitation",
                    object_id=existing_invitation.id,
                    description=f"{request.user.username} send new invitation to {existing_invitation.email}",
                )
            return Response("A new invitation has been sent to this email.", status=200)
        except Invitation.DoesNotExist:
            return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        with transaction.atomic():
            invitation = serializer.save(inviter=self.request.user)
            send_invitation_email(invitation)
            log_activity(
                user=self.request.user,
                action="Send invitation",
                model_name="Invitation",
                object_id=invitation.id,
                description=f"{self.request.user.username} send invitation to {invitation.email} to login as a recruiter",
            )


class AcceptInvitationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, token):
        try:
            invitation = Invitation.objects.get(token=token, status="Pending")
        except Invitation.DoesNotExist:
            return Response({"detail": "Invalid or expired token."}, status=400)
        if invitation.is_expired():
            invitation.status = "Expired"
            invitation.save()
            return Response({"detail": "This invitation has expired."}, status=400)
        password = request.data.get("password")
        if not password:
            return Response(
                {"detail": "Password is required."}, status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.create_user(
            email=invitation.email,
            full_name=invitation.full_name,
            password=password,
            user_type="Recruiter",
            company=invitation.inviter.company,
            approval_status="Approved",
        )
        
        user_permissions = UserPermissions.objects.create(
            user=user,
            can_manage_jobs=invitation.can_manage_jobs,
            can_manage_applicants=invitation.can_manage_applicants,
            can_edit_company=invitation.can_edit_company,
            can_manage_recruiters=invitation.can_manage_recruiters,
            can_manage_visitors=invitation.can_manage_visitors,
        )
        
        otp = OTP.create(user.id, "Registration")
        user.otp_verified = True
        user.is_active = True
        user.login_count += 1
        tokens = get_tokens(user)
        res = get_response(user.get_login_response(), tokens)
        user.save()
        otp.is_used = True
        otp.save()
        invitation.status = "Accepted"
        invitation.save()
        
        return Response(res, status=200)
