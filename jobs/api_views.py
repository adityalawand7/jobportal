"""
DRF-wrapped API views for the jobs app.

These are thin wrappers around the existing business logic.
The @api_view decorator gives us:
  1. DRF's Request/Response objects (nicer than raw Django)
  2. Browsable API (test endpoints in browser)
  3. Automatic content negotiation (JSON, HTML, etc.)

The @extend_schema decorator tells drf-spectacular
what each endpoint accepts and returns, so Swagger
can generate documentation automatically.
"""

import json
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter

from django.contrib.auth.models import User
from .models import Job, Application
from users.models import Profile
from .serializers import (
    JobSerializer, JobCreateSerializer,
    ApplicationSerializer, ApplyToJobSerializer,
    UpdateStatusSerializer
)
from .emails import send_application_received_email, send_status_update_email


@extend_schema(
    summary="List all jobs",
    description="Returns a list of all job postings. Supports search, filtering by employment_type/location, and pagination.",
    parameters=[
        OpenApiParameter(name='search', description='Search jobs by title or description', required=False, type=str),
        OpenApiParameter(name='employment_type', description='Filter by type: full-time, part-time, internship', required=False, type=str),
        OpenApiParameter(name='location', description='Filter by location (case-insensitive partial match)', required=False, type=str),
        OpenApiParameter(name='page', description='Page number for pagination', required=False, type=int),
    ],
    responses=JobSerializer(many=True)
)
@api_view(['GET'])
def job_list(request):
    from django.db.models import Q
    from django.core.paginator import Paginator

    jobs = Job.objects.all().order_by('-created_at')

    search = request.GET.get('search', '')
    employment_type = request.GET.get('employment_type', '')
    location = request.GET.get('location', '')

    if search:
        jobs = jobs.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    if employment_type:
        jobs = jobs.filter(employment_type=employment_type)
    if location:
        jobs = jobs.filter(location__icontains=location)

    paginator = Paginator(jobs, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    serializer = JobSerializer(page_obj, many=True)
    return Response({
        "count": paginator.count,
        "total_pages": paginator.num_pages,
        "current_page": page_obj.number,
        "results": serializer.data
    })


@extend_schema(
    summary="Create a new job",
    description="Creates a new job posting. Only users with 'employer' role can create jobs.",
    request=JobCreateSerializer,
    responses={201: JobSerializer}
)
@api_view(['POST'])
def create_job(request):
    title = request.data.get("title")
    description = request.data.get("description", "")
    created_by_id = request.data.get("created_by_id")

    if not title:
        return Response(
            {"error": "title is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    if not created_by_id:
        return Response(
            {"error": "created_by_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.get(id=created_by_id)
    except User.DoesNotExist:
        return Response(
            {"error": "User not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        profile = Profile.objects.get(user=user)
    except Profile.DoesNotExist:
        return Response(
            {"error": "Profile not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role != "employer":
        return Response(
            {"error": "Only employers can create jobs"},
            status=status.HTTP_403_FORBIDDEN
        )

    job = Job.objects.create(
        title=title,
        description=description,
        created_by=user
    )

    return Response({
        "message": "Job created successfully",
        "job_id": job.id,
        "title": job.title
    }, status=status.HTTP_201_CREATED)


@extend_schema(
    summary="Get job details",
    description="Returns detailed information about a specific job posting.",
    responses=JobSerializer
)
@api_view(['GET'])
def job_details(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
        serializer = JobSerializer(job)
        return Response(serializer.data)
    except Job.DoesNotExist:
        return Response(
            {"error": "Job not found"},
            status=status.HTTP_404_NOT_FOUND
        )


@extend_schema(
    summary="Delete a job",
    description="Deletes a job posting by ID.",
    responses={200: dict}
)
@api_view(['DELETE'])
def delete_job(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
        job.delete()
        return Response({"message": "Job deleted successfully"})
    except Job.DoesNotExist:
        return Response(
            {"error": "Job not found"},
            status=status.HTTP_404_NOT_FOUND
        )


@extend_schema(
    summary="Update a job",
    description="Updates job title and/or description. Supports partial updates.",
    request=JobCreateSerializer,
    responses=JobSerializer
)
@api_view(['PUT'])
def update_job(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {"error": "Job not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    title = request.data.get("title")
    description = request.data.get("description")

    if title:
        job.title = title
    if description:
        job.description = description

    job.save()

    return Response({
        "message": "Job updated successfully",
        "id": job_id,
        "title": job.title,
        "description": job.description
    })


@extend_schema(
    summary="List jobs by user",
    description="Returns all jobs posted by a specific user.",
    responses=JobSerializer(many=True)
)
@api_view(['GET'])
def jobs_by_user(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {"error": "User not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    jobs = user.jobs.all()
    serializer = JobSerializer(jobs, many=True)
    return Response(serializer.data)


@extend_schema(
    summary="Apply to a job",
    description="Submit a job application. Only users with 'employee' role can apply. Duplicate applications are prevented.",
    request=ApplyToJobSerializer,
    responses={201: ApplicationSerializer}
)
@api_view(['POST'])
def apply_to_job(request):
    job_id = request.data.get("job_id")
    applicant_id = request.data.get("applicant_id")

    if not job_id or not applicant_id:
        return Response(
            {"error": "job_id and applicant_id are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {"error": "Job not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        applicant = User.objects.get(id=applicant_id)
    except User.DoesNotExist:
        return Response(
            {"error": "User not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        profile = Profile.objects.get(user=applicant)
    except Profile.DoesNotExist:
        return Response(
            {"error": "Profile not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role != "employee":
        return Response(
            {"error": "Only employees can apply"},
            status=status.HTTP_403_FORBIDDEN
        )

    if Application.objects.filter(job=job, applicant=applicant).exists():
        return Response(
            {"error": "You have already applied to this job"},
            status=status.HTTP_400_BAD_REQUEST
        )

    application = Application.objects.create(
        job=job,
        applicant=applicant
    )

    send_application_received_email(job, applicant)

    return Response({
        "message": "Application submitted successfully",
        "application_id": application.id
    }, status=status.HTTP_201_CREATED)


@extend_schema(
    summary="View applications for a job",
    description="Returns all applications for a specific job. Only the employer who created the job can view them.",
    parameters=[
        OpenApiParameter(name='employer_id', description='ID of the employer (must be the job creator)', required=True, type=int),
    ],
    responses=ApplicationSerializer(many=True)
)
@api_view(['GET'])
def applications_for_job(request, job_id):
    employer_id = request.GET.get("employer_id")

    if not employer_id:
        return Response(
            {"error": "employer_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {"error": "Job not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.created_by.id != int(employer_id):
        return Response(
            {"error": "You are not allowed to view these applications"},
            status=status.HTTP_403_FORBIDDEN
        )

    applications = job.applications.all()
    serializer = ApplicationSerializer(applications, many=True)
    return Response(serializer.data)


@extend_schema(
    summary="List jobs applied by user",
    description="Returns all jobs that a specific user has applied to.",
    responses=ApplicationSerializer(many=True)
)
@api_view(['GET'])
def jobs_applied_by_user(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {"error": "User not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    applications = user.applications.all()
    serializer = ApplicationSerializer(applications, many=True)
    return Response(serializer.data)


@extend_schema(
    summary="Update application status",
    description="Updates the status of a job application (applied/shortlisted/rejected). Only the employer who created the job can update.",
    request=UpdateStatusSerializer,
    responses=ApplicationSerializer
)
@api_view(['PUT'])
def update_application_status(request, application_id):
    employer_id = request.data.get("employer_id")
    new_status = request.data.get("status")

    if not employer_id or not new_status:
        return Response(
            {"error": "employer_id and status are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if new_status not in ["applied", "shortlisted", "rejected"]:
        return Response(
            {"error": "Invalid status"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        application = Application.objects.get(id=application_id)
    except Application.DoesNotExist:
        return Response(
            {"error": "Application not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    if application.job.created_by.id != int(employer_id):
        return Response(
            {"error": "You are not allowed to update this application"},
            status=status.HTTP_403_FORBIDDEN
        )

    application.status = new_status
    application.save()

    send_status_update_email(application)

    return Response({
        "message": "Application status updated successfully",
        "application_id": application.id,
        "status": application.status
    })
