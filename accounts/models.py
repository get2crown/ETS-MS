# accounts/models.py - ONLY User model
from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid

class User(AbstractUser):
    # Office/Role Choices based on NPA structure
    OFFICE_CHOICES = [
        ('executive_director', 'Executive Director'),
        ('general_manager', 'General Manager'),
        ('assistant_general_manager', 'Assistant General Manager'),
        ('chief_port_engineer', 'Chief Port Engineer'),
        ('unit_head', 'Unit Head'),
        ('engineer', 'Engineer'),
    ]
    
    # Grade Levels for Engineers
    GRADE_LEVEL_CHOICES = [
        (18, 'GL 18 - Executive Director'),
        (17, 'GL 17 - General Manager'),
        (16, 'GL 16 - Asst. General Manager'),
        (15, 'GL 15 - Principal Manager'),
        (14, 'GL 14 - Senior Manager'),
        (13, 'GL 13 - Manager'),
        (12, 'GL 12 - Asst. Manager'),
        (10, 'GL 10 - Senior'),
        (9, 'GL 9 -  I'),
        (8, 'GL 8 -  II'),
    ]
    
    # Department Choices
    DEPARTMENT_CHOICES = [
        ('civil', 'Civil Engineering'),
        ('electrical', 'Electrical Engineering'),
        
        ('marine', 'Marine Engineering'),
        ('planning', 'Planning & Design'),
        ('maintenance', 'Maintenance'),
        ('dredging', 'Dredging'),
        
    ]
    
    # Port Location Choices
    PORT_LOCATION_CHOICES = [
        ('hq', 'Headquarters (HQ)'),
        ('lpc', 'Lagos Port Complex (LPC)'),
        ('tincan', 'Tincan Island Port Complex (TCIPC)'),
        ('rivers', 'Rivers Port (RP)'),
        ('delta', 'Delta Port (DP)'),
        ('calabar', 'Calabar Port (CAL)'),
        ('lekki', 'Lekki Port'),
        ('flt', 'Federal Lighter Terminal Onne (FLT)'),
        ('fot', 'Federal Ocean Terminal (FOT)'),
        ('other', 'Other'),
    ]
    
    # User fields
    office = models.CharField(max_length=50, choices=OFFICE_CHOICES, default='engineer')
    grade_level = models.IntegerField(choices=GRADE_LEVEL_CHOICES, null=True, blank=True)
    department = models.CharField(max_length=50, choices=DEPARTMENT_CHOICES)
    port_location = models.CharField(max_length=50, choices=PORT_LOCATION_CHOICES, default='hq', help_text="Port location for port-level roles")
    employee_id = models.CharField(max_length=50, unique=True)
    phone_number = models.CharField(max_length=20)
    signature_pin = models.CharField(max_length=6, blank=True, null=True)
    pin_set = models.BooleanField(default=False)
    is_approving_officer = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-grade_level', 'last_name']
    
    def __str__(self):
        return f"{self.get_full_name()} - {self.get_office_display()}"