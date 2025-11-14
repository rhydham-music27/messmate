from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        RESTAURANT_OWNER = "RESTAURANT_OWNER", "Restaurant Owner"
        DELIVERY_PERSONNEL = "DELIVERY_PERSONNEL", "Delivery Personnel"
        ADMIN = "ADMIN", "Admin"

    phone_number = models.CharField(max_length=15, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)

    def get_full_name(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username

    def is_student(self):
        return self.role == self.Role.STUDENT

    def is_restaurant_owner(self):
        return self.role == self.Role.RESTAURANT_OWNER

    def is_delivery_personnel(self):
        return self.role == self.Role.DELIVERY_PERSONNEL

    def is_admin_user(self):
        return self.role == self.Role.ADMIN

    def __str__(self):
        return self.username

    class Meta:
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
        ]
        verbose_name = 'User'
        verbose_name_plural = 'Users'
