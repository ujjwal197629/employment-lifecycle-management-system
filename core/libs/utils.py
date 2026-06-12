import base64
import io
import os
from urllib.request import urlopen
from PIL import Image
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from apps.adminapi.models import Interview
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from apps.superadmin.models import ActivityLog
from apps.users.models import CV
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader
from reportlab.lib.enums import TA_JUSTIFY
from apps.users.models import User


def validate_password(password):
    if len(password) < 8:
        return False
    if not any(char.isdigit() for char in password):
        return False
    if not any(char.isupper() for char in password):
        return False
    if not any(char.islower() for char in password):
        return False
    return True


def decrypt_data(data):
    secret_key = settings.CRYPTOGRAPHY_KEY
    encrypted_payload = base64.b64decode(data)
    iv = encrypted_payload[:16]
    encrypted_data = encrypted_payload[16:]
    key = bytes.fromhex(secret_key)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(encrypted_data) + decryptor.finalize()
    unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
    decrypted_data = unpadder.update(padded_data) + unpadder.finalize()
    return decrypted_data.decode()
    # return data


def encrypt_data(data):
    secret_key = settings.CRYPTOGRAPHY_KEY
    key = bytes.fromhex(secret_key)
    if len(key) != 32:
        raise ValueError("The secret key must be 32 bytes long")
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    padder = padding.PKCS7(algorithms.AES.block_size).padder()
    padded_data = padder.update(data.encode()) + padder.finalize()
    encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
    encrypted_payload = iv + encrypted_data
    return base64.b64encode(encrypted_payload).decode()


def generate_pdf_from_cv(cv):

    buffer = io.BytesIO()
    p = canvas.Canvas(
        buffer, pagesize=A4
    )  # TODO may need to change this library to pillow or some other better ones for better pdf
    width, height = A4

    # cv = CV.objects.create(user=user)
    # y = 830

    y_pos = height - 50
    x_pos = 20

    def separator_line():
        nonlocal y_pos
        p.line(40,y_pos,width-10,y_pos)
        y_pos-=20
        
    
    photo_size=120
    
    def extract_contents_to_half_width(contents, font="Helvetica", size=12,bold=False,alignment=1):
        nonlocal y_pos  # Assuming y_pos is defined outside this function

        # Define paragraph style
        style = ParagraphStyle(
            name="Normal",
            fontName=font,
            fontSize=size,
            leading=size + 4,
            rightIndent=100,
            justifyBreaks=180,
            alignment=TA_JUSTIFY,
        )  # Adjust leading as needed

        # Create a Paragraph object with the specified style
        para = Paragraph(contents, style)

        # Draw the Paragraph on the canvas
          # Adjust width and height as needed
        para_width,para_height=para.wrap(400,180)
        #para.wrapOn(p, 400, 40)
        para.drawOn(p, 50, y_pos-para_height)
        
    
    # Update y_pos for the next text placement
        if para.height<photo_size:
            y_pos -= photo_size+5
        else:
            y_pos-=para.height+10
        
    def extract_contents_to_full_width(contents, font="Helvetica", size=12,bold=False,alignment=1):
        nonlocal y_pos  # Assuming y_pos is defined outside this function
        
        # Define paragraph style
        style = ParagraphStyle(name='Normal',
                            fontName=font,
                            fontSize=size,
                            leading=size + 4,rightIndent=-120,justifyBreaks=180,alignment=TA_JUSTIFY)  # Adjust leading as needed
        # Create a Paragraph object with the specified style
        para = Paragraph(contents, style)
        
        # Draw the Paragraph on the canvas
          # Adjust width and height as needed
        para_width,para_height=para.wrap(400,100)
        #para.wrapOn(p, 400, 40)
        para.drawOn(p, 50, y_pos-para_height)
    
    # Update y_pos for the next text placement
        
        y_pos -= para.height+10
 
    
    
    p.setFont("Helvetica-Bold", 22)
    p.drawString(200, y_pos, "Curriculum Vitae ")
    y_pos -= 50

    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Professional Summary")
    y_pos-=10
    profile_picture=cv.user.profile_picture
       
    
    if profile_picture:
        
        photo_path=profile_picture.url
        profile_picture=ImageReader(photo_path)
        p.drawImage(photo_path,450,height-212,photo_size-20,photo_size-20)
      
            
        extract_contents_to_half_width(cv.professional_summary)
    else:
        extract_contents_to_full_width(cv.professional_summary)
            
    
    
    
    separator_line()

    y_pos -= 10
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Personal Details")
    y_pos-=20
    
  
          
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Full Name: ")
    p.setFont("Helvetica", 12)
           
    p.drawString(180, y_pos, cv.user_info.get("full_name"))
    y_pos -= 20
            
           

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Email: ")
    p.setFont("Helvetica", 12)
    p.drawString(180, y_pos, cv.user_info.get("email"))
    y_pos -= 20

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Phone Number: ")
    p.setFont("Helvetica", 12)
    p.drawString(180, y_pos, cv.user_info.get("phone_number"))
    y_pos -= 20

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Country: ")
    p.setFont("Helvetica", 12)
    p.drawString(180, y_pos, cv.user_info.get("country", "N/A"))
    y_pos -= 20

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Date of Birth: ")
    p.setFont("Helvetica", 12)
    p.drawString(180, y_pos, cv.user_info.get("date_of_birth", "N/A"))
    y_pos -= 20

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y_pos, "Gender: ")
    p.setFont("Helvetica", 12)
    p.drawString(180, y_pos, cv.user_info.get("gender", "N/A"))

    y_pos -= 10

    separator_line()

    y_pos -= 10

    # Education
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Education")
    y_pos-=20
    

    for education in cv.educations:
        if y_pos < 60:
            p.showPage()
            y_pos = 780
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y_pos, "\u2022")
        p.drawString(60, y_pos, education["course_name"])
        p.setFont("Helvetica", 12)
        y_pos -= 20
        p.drawString(
            60, y_pos, f"-  {education['start_date']} to {education['end_date']}"
        )
        y_pos -= 20
        p.drawString(60, y_pos, f"-  {education['institution_name']}")
        y_pos -= 10

    separator_line()
    y_pos -= 10
    
    #Experience
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Experience")
    y_pos-=20
    
 

    for experience in cv.experiences:
        if y_pos < 60:
            p.showPage()
            y_pos = 780

        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y_pos, "\u2022")
        p.drawString(60, y_pos, experience["position_name"])
        p.setFont("Helvetica", 12)
        y_pos -= 20
        p.drawString(
            60, y_pos, f"-  {experience['started_date']} to {experience['ended_date']}"
        )
        y_pos -= 20
        p.drawString(60, y_pos, f"-  {experience['company_name']}")
        y_pos -= 10

 

    separator_line()

    y_pos -= 10
    # Skills
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Skills")
    y_pos -= 20

    p.setFont("Helvetica", 12)

    for skill in cv.skills:
        if y_pos < 60:
            p.showPage()
            y_pos = 780

        p.drawString(50, y_pos, "\u2022")
        # y_pos -= 10
        p.drawString(
            60,
            y_pos,
            skill,
        )
        y_pos -= 20

    y_pos += 10

    separator_line()

    y_pos -= 10

    # Languages
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Languages")
    y_pos -= 20
    # y_pos -= 30

    p.setFont("Helvetica", 12)

    for language in cv.languages:
        if y_pos < 60:
            p.showPage()
            y_pos = 780
        p.drawString(50, y_pos, "\u2022")
        p.drawString(
            60,
            y_pos,
            language,
        )
        y_pos -= 20

    y_pos += 10

    separator_line()

    y_pos -= 10

    # Certificates
    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y_pos, "Certificates")
    y_pos -= 20

    p.setFont("Helvetica", 12)

    for certificate in cv.certificates:
        if y_pos < 60:
            p.showPage()
            y_pos = 780

        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y_pos, "\u2022")
        p.drawString(60, y_pos, certificate["certificate_title"])
        p.setFont("Helvetica", 12)
        y_pos -= 20
        p.drawString(60, y_pos, f"-  {certificate['received_date']}")
        y_pos -= 20
        p.drawString(60, y_pos, f"-  {certificate['institution_name']}")
        y_pos -= 30
        

    y_pos -= 20


    p.showPage()
    p.save()

    pdf = buffer.getvalue()
    buffer.close()
    return pdf

def advance_application_stage(current_instance):
    application = current_instance.application
    next_order = current_instance.order + 1
    if next_order > 6:
        application.status = "Completed"
        application.save()
        return
    next_status = None
    for model in [Medical, Shram, PoliceReport, Interview, Orientation, Ticket]:
        next_instance = model.objects.filter(application=application, order=next_order).first()
        if next_instance:
            next_status = model.__name__
            break

    if next_status:
        application.status = next_status
        application.save()


def log_activity(user, action, model_name, object_id, description):
    ActivityLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=object_id,
        description = description
    )
