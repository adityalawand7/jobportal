from django.http import JsonResponse, HttpResponse
from .models import Job, Application
from users.models import Profile
import json
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect

# Create your views here.
def job_list(request):
    jobs = Job.objects.all()

    data = []
    for job in jobs:
        data.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "created_by": job.created_by.username
        })
    
    return JsonResponse(data, safe=False)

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

    return JsonResponse({
        "message": "Application status updated successfully",
        "application_id": application.id,
        "status": application.status
    })

def job_list_page(request):
    jobs = Job.objects.all()

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": jobs,
            "page_title": "Available Jobs"
        }
    )

def job_detail_page(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return JsonResponse(
            {"error": "Job not found"},
            status=404
        )

    return render(
        request,
        "jobs/job_detail.html",
        {"job": job}
    )

def my_jobs_page(request, user_id):
    jobs = Job.objects.filter(created_by_id=user_id)

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": jobs,
            "page_title": "My Posted Jobs"
        }
    )

def create_job_page(request):
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    if request.method == "GET":
        return render(request, "jobs/create_job.html")

    title = request.POST.get("title")
    description = request.POST.get("description")

    if not title:
        return render(
            request,
            "jobs/create_job.html",
            {"error": "Title is required"}
        )

    job = Job.objects.create(
        title=title,
        description=description,
        created_by=request.user
    )

    return redirect(f"/jobs/page/my/{request.user.id}/")