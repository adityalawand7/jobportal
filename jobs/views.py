from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Job, Application
from users.models import Profile
import json
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from django.contrib import messages
from .emails import send_application_received_email, send_status_update_email

# Create your views here.
def job_list(request):
    search = request.GET.get('search', '')
    employment_type = request.GET.get('employment_type', '')
    location = request.GET.get('location', '')

    jobs = Job.objects.all().order_by('-created_at')

    if search:
        jobs = jobs.filter(Q(title__icontains=search) | Q(description__icontains=search))
    
    if employment_type:
        jobs = jobs.filter(employment_type=employment_type)
    
    if location:
        jobs = jobs.filter(location__icontains=location)
    
    paginator = Paginator(jobs, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    data = []
    for job in page_obj:
        data.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "created_by": job.created_by.username
        })
    
    return JsonResponse({
        "results": data,
        "count": paginator.count,
        "num_pages": paginator.num_pages,
        "current_page": page_obj.number,
        "has_next": page_obj.has_next(),
        "has_previous": page_obj.has_previous(),
    }, safe=False)

@csrf_exempt
def create_job(request):
    if request.method == "POST":
        data = json.loads(request.body)

        title = data.get("title")
        description = data.get("description")
        created_by_id = data.get("created_by_id")

        if not title:
            return JsonResponse(
                {"error": "title is required"}, status = 400
            )

        if not created_by_id:
            return JsonResponse(
                {"error": "created_by_id is required"}, status=400
            )

        try:
            user = User.objects.get(id=created_by_id)
        except User.DoesNotExist:
            return JsonResponse(
                {"error":"User not found"}, status=404
            )
        try:
            profile = Profile.objects.get(user=user)
        except Profile.DoesNotExist:
            return JsonResponse(
                {"error": "Profile not found"},
                status=404
            )

        if profile.role != "employer":
            return JsonResponse(
                {"error": "Only employers can create jobs"},
                status=403
            )
        job = Job.objects.create(title = title, description = description, created_by = user)

        return JsonResponse({
            "message": "Job created successfully",
            "job_id": job.id,
            "title": job.title
        })
    return JsonResponse({"error":"Only POST method allowed"}, status=405)

def job_details(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
        
        return JsonResponse({
            "id": job_id,
            "title": job.title,
            "description": job.description,
            "created_by": job.created_by.username
        })
    except Job.DoesNotExist:
        return JsonResponse(
            {"error": "Job not found"}, status = 404
        )

@csrf_exempt   
def delete_job(request, job_id):
    if request.method != "DELETE":
        return JsonResponse(
            {"error":"Only DELETE method allowed"},
            status = 405
        )
    
    try:
        job = Job.objects.get(id=job_id)
        job.delete()

        return JsonResponse({
            "message": "Job deleted successfully"
        })
    except Job.DoesNotExist:
        return JsonResponse(
            {"error":"Job not found"},
            status = 404
        )
    
@csrf_exempt
def update_job(request, job_id):
    if request.method != "PUT":
        return JsonResponse(
            {"error":"Only PUT method allowed"}, status=405
        )
    try:
        job = Job.objects.get(id=job_id)

        data = json.loads(request.body)

        title = data.get("title")
        description = data.get("description")

        if title:
            job.title = title
        
        if description:
            job.description = description

        job.save()

        return JsonResponse({
            "message": "Job updated successfully",
            "id": job_id,
            "title": title,
            "description": description
        })
    except Job.DoesNotExist:
        return JsonResponse(
            {"error": "Job not found"}, status=404
        )
    
def jobs_by_user(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse(
            {"error": "User not found"},
            status=404
        )

    jobs = user.jobs.all()

    data = []

    for job in jobs:
        data.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "created_by": user.username
        })

    return JsonResponse(data, safe=False)

@csrf_exempt
def apply_to_job(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST method allowed"},
            status=405
        )

    data = json.loads(request.body)

    job_id = data.get("job_id")
    applicant_id = data.get("applicant_id")

    if not job_id or not applicant_id:
        return JsonResponse(
            {"error": "job_id and applicant_id are required"},
            status=400
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return JsonResponse(
            {"error": "Job not found"},
            status=404
        )

    try:
        applicant = User.objects.get(id=applicant_id)
    except User.DoesNotExist:
        return JsonResponse(
            {"error": "User not found"},
            status=404
        )

    try:
        profile = Profile.objects.get(user=applicant)
    except Profile.DoesNotExist:
        return JsonResponse(
            {"error": "Profile not found"},
            status=404
        )

    if profile.role != "employee":
        return JsonResponse(
            {"error": "Only employees can apply"},
            status=403
        )
    if Application.objects.filter(job=job, applicant=applicant).exists():
        return JsonResponse(
            {"error": "You have already applied to this job"},
            status=400
        )

    application = Application.objects.create(
        job=job,
        applicant=applicant
    )

    send_application_received_email(job, applicant)

    return JsonResponse({
        "message": "Application submitted successfully",
        "application_id": application.id
    })

def applications_for_job(request, job_id):
    employer_id = request.GET.get("employer_id")

    if not employer_id:
        return JsonResponse(
            {"error": "employee_id is required"}, status=400
        )
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return JsonResponse(
            {"error":"Job not found"}, status=404
        )
    
    if job.created_by.id != int(employer_id):
        return JsonResponse(
            {"error": "You are not allowed to view these applications"}, status=403
        )

    applications = job.applications.all()

    data = []

    for application in applications:
        data.append({
            "application_id": application.id,
            "status": application.status,
            "applicant":{
                "id": application.applicant.id,
                "username": application.applicant.username
            }
        })
    
    return JsonResponse(data, safe=False)

def jobs_applied_by_user(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse(
            {"error": "User not found"}, status=404
        )
    
    applications = user.applications.all()

    data = []

    for application in applications:
        data.append({
            "application_id": application.id,
            "job":{
                "id": application.job.id,
                "title": application.job.title
            }
        })

    return JsonResponse(data, safe=False)

@csrf_exempt
def update_application_status(request, application_id):
    if request.method != "PUT":
        return JsonResponse(
            {"error": "Only PUT method allowed"},
            status=405
        )

    data = json.loads(request.body)

    employer_id = data.get("employer_id")
    status = data.get("status")

    if not employer_id or not status:
        return JsonResponse(
            {"error": "employer_id and status are required"},
            status=400
        )

    if status not in ["applied", "shortlisted", "rejected"]:
        return JsonResponse(
            {"error": "Invalid status"},
            status=400
        )

    try:
        application = Application.objects.get(id=application_id)
    except Application.DoesNotExist:
        return JsonResponse(
            {"error": "Application not found"},
            status=404
        )

    if application.job.created_by.id != int(employer_id):
        return JsonResponse(
            {"error": "You are not allowed to update this application"},
            status=403
        )

    application.status = status
    application.save()

    send_status_update_email(application)

    return JsonResponse({
        "message": "Application status updated successfully",
        "application_id": application.id,
        "status": application.status
    })

def job_list_page(request):
    search = request.GET.get('search', '')
    employment_type = request.GET.get('employment_type', '')
    location = request.GET.get('location', '')

    jobs = Job.objects.all().order_by('-created_at')

    if search:
        jobs = jobs.filter(Q(title__icontains=search) | Q(description__icontains=search))
    
    if employment_type:
        jobs = jobs.filter(employment_type=employment_type)
    
    if location:
        jobs = jobs.filter(location__icontains=location)
    
    paginator = Paginator(jobs, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    show_post_job = False

    if request.user.is_authenticated:
        profile = Profile.objects.get(user=request.user)
        if profile.role == "employer":
            show_post_job = True

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": page_obj,
            "page_obj": page_obj,
            "search": search,
            "employment_type": employment_type,
            "location": location,
            "page_title": "Available Jobs",
            "show_post_job": show_post_job
        }
    )
def job_detail_page(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return render_error_page(
            request,
            "Job not found",
            404
        )

    has_applied = False
    applications = None
    if request.user.is_authenticated:
        if request.user == job.created_by:
            applications = job.applications.all()
        else:
            has_applied = Application.objects.filter(
                job=job, applicant=request.user
            ).exists()

    return render(
        request,
        "jobs/job_detail.html",
        {
            "job": job,
            "has_applied": has_applied,
            "applications": applications
        }
    )

def update_application_status_page(request, application_id):
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    try:
        application = Application.objects.get(id=application_id)
    except Application.DoesNotExist:
        return render_error_page(request, "Application not found", 404)

    if application.job.created_by != request.user:
        return render_error_page(request, "You are not allowed to update this application", 403)

    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in ["applied", "shortlisted", "rejected"]:
            application.status = new_status
            application.save()
            send_status_update_email(application)
            messages.success(request, f"Application status updated to {new_status.upper()}!")
        else:
            messages.error(request, "Invalid status choice")

    return redirect(f"/jobs/page/{application.job.id}/")

def my_jobs_page(request, user_id):

    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    if request.user.id != user_id:
        return render_error_page(
            request,
            "You are not allowed to view these jobs",
            403
        )

    jobs = Job.objects.filter(created_by_id=user_id)

    show_post_job = False

    profile = Profile.objects.get(user=request.user)

    if profile.role == "employer":
        show_post_job = True

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": jobs,
            "page_title": "My Posted Jobs",
            "show_post_job": show_post_job
        }
    )

def create_job_page(request):
    
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    profile = Profile.objects.get(user=request.user)

    if profile.role != "employer":
        return render_error_page(
            request,
            "Only employers can create jobs",
            403
        )

    if request.method == "GET":
        return render(request, "jobs/create_job.html")

    title = request.POST.get("title")
    description = request.POST.get("description")
    location = request.POST.get("location")
    employment_type = request.POST.get("employment_type")

    if not title:
        return render(
            request,
            "jobs/create_job.html",
            {"error": "Title is required"}
        )

    job = Job.objects.create(
        title=title,
        description=description,
        location=location,
        employment_type=employment_type,
        created_by=request.user
    )

    messages.success(request, "Job created successfully")

    return redirect(f"/jobs/page/my/{request.user.id}/")

def edit_job_page(request, job_id):

    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    try:
        job = Job.objects.get(id=job_id)

    except Job.DoesNotExist:
        return render_error_page(
            request,
            "Job not found",
            404
        )

    if request.user != job.created_by:
            return render_error_page(
            request,
            "Job not found",
            404
        )

    if request.method == "GET":
        return render(
            request,
            "jobs/edit_job.html",
            {"job": job}
        )

    title = request.POST.get("title")
    description = request.POST.get("description")
    location = request.POST.get("location")
    employment_type = request.POST.get("employment_type")

    if not title:
        return render(
            request,
            "jobs/edit_job.html",
            {
                "job": job,
                "error": "Title is required"
            }
        )

    job.title = title
    job.description = description
    job.location = location
    job.employment_type = employment_type
    job.save()
    messages.success(request, "Job updated successfully")
    return redirect(f"/jobs/page/{job.id}/")

def apply_to_job_page(request, job_id):
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return render_error_page(request, "Job not found", 404)

    profile = Profile.objects.get(user=request.user)

    if profile.role != "employee":
        return render_error_page(
            request, "Only employees can apply to jobs", 403
        )

    if Application.objects.filter(job=job, applicant=request.user).exists():
        messages.error(request, "You have already applied to this job")
        return redirect(f"/jobs/page/{job.id}/")

    Application.objects.create(job=job, applicant=request.user)

    send_application_received_email(job, request.user)

    messages.success(request, f"Successfully applied to {job.title}!")
    return redirect(f"/jobs/page/{job.id}/")

def render_error_page(request, message, status_code):

    return render(
        request,
        "error.html",
        {
            "message": message,
            "status_code": status_code
        },
        status=status_code
    )