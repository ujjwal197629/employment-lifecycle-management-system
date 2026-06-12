from django.contrib import admin

from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket

# Register your models here.
# admin.site.register(Medical)
# admin.site.register(PoliceReport)
# admin.site.register(Orientation)
# admin.site.register(Ticket)
# admin.site.register(Shram)

@admin.register(Medical)
class MedicalAdmin(admin.ModelAdmin):
    list_display = ["id", "application"]
    
@admin.register(PoliceReport)
class PoliceReportAdmin(admin.ModelAdmin):
    list_display = ["id", "application"]
    
@admin.register(Shram)
class ShramAdmin(admin.ModelAdmin):
    list_display = ["id", "application"]
    
@admin.register(Orientation)
class OrientationAdmin(admin.ModelAdmin):
    list_display = ["id", "application"]
    
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["id", "application"]