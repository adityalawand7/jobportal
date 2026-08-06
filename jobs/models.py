from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Job(models.Model):
    EMPLOYMENT_TYPE_CHOICES = [
        ("full-time", "Full Time"),
        ("part-time", "Part Time"),
        ("internship", "Internship"),
    ]

    title = models.CharField(max_length=100)
    description = models.TextField()

    location = models.CharField(max_length=100, blank=True)

    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPE_CHOICES,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="jobs"
    )

    def __str__(self):
        return self.title

class Application(models.Model):
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="applications"
    )

    applicant = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="applications"
    )

    status = models.CharField(
        max_length=20,
        default="applied"
    )
    
    def __str__(self):
        return f"{self.applicant.username} applied to {self.job.title}"