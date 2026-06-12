from django.db import models

from apps.job.models import JobApplication

# Create your models here.

class Shram(models.Model):
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="shram"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="shrams", null=True)
    job_position = models.CharField(max_length=255, blank=True, null=True)
    company_name = models.CharField(max_length=255, blank=True, null=True)
    investment_required = models.FloatField(blank=True, null=True)
    job_salary = models.FloatField(blank=True, null=True)
    working_hours = models.PositiveBigIntegerField(null=True, blank=True)
    shram_document = models.FileField(upload_to="applications/shram", blank=True, null=True)
    status = models.CharField(max_length=32, choices=[("Ongoing", "Ongoing"), ("Passed", "Passed"), ("Failed", "Failed")], default="Ongoing")
    order =  models.PositiveIntegerField( blank=True, null=True)
    
class PoliceReport(models.Model):
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="police_report"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="police_reports", null=True)
    official_link = models.URLField(blank=True, null=True)
    police_report_document = models.FileField(upload_to="applications/police_report", blank=True, null=True)
    status = models.CharField(max_length=32, choices=[("Ongoing", "Ongoing"), ("Passed", "Passed"), ("Failed", "Failed")], default="Ongoing")
    order =  models.PositiveIntegerField( blank=True, null=True)
    
class Medical(models.Model):
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="medical"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="medicals", null=True)
    medical_date = models.DateField(null=True, blank=True)
    website_link = models.URLField(blank=True, null=True)
    cost = models.FloatField(blank=True, null=True)
    medical_provided_by_manpower = models.BooleanField(default=False)
    service = models.CharField(max_length=255,  blank=True, null=True)
    queries_contact_number = models.CharField(max_length=10, blank=True, null=True)
    service_contact_number = models.CharField(max_length=10, blank=True, null=True)
    medical_document = models.FileField(upload_to="applications/medical", blank=True, null=True)
    status = models.CharField(max_length=32, choices=[("Ongoing", "Ongoing"), ("Passed", "Passed"), ("Failed", "Failed")], default="Ongoing")
    order =  models.PositiveIntegerField( blank=True, null=True)
    
class Ticket(models.Model):
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="ticket"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="tickets", null=True)
    receiving_date = models.DateField(blank=True, null=True)
    receiving_time = models.TimeField(blank=True, null=True)
    receiving_address = models.CharField(max_length=255, blank=True, null=True)
    ticket = models.FileField(upload_to="applications/ticket", blank=True, null=True)
    status = models.CharField(max_length=32, choices=[("Ongoing", "Ongoing"), ("Passed", "Passed"), ("Failed", "Failed")], default="Ongoing")
    order =  models.PositiveIntegerField( blank=True, null=True)
    
class Orientation(models.Model):
    application = models.OneToOneField(
        JobApplication, on_delete=models.CASCADE, related_name="orientation"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="orientations", null=True)
    venue = models.CharField(max_length=255, blank=True, null=True)
    date =models.DateField(blank=True, null=True)
    time = models.TimeField(blank=True, null=True)
    orientation_document = models.FileField(upload_to="applications/orientation", blank=True, null=True)
    status = models.CharField(max_length=32, choices=[("Ongoing", "Ongoing"), ("Passed", "Passed"), ("Failed", "Failed")], default="Ongoing")
    order =  models.PositiveIntegerField( blank=True, null=True)