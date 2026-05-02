from django.http import JsonResponse, HttpResponse
from .models import Job
import json
from django.views.decorators.csrf import csrf_exempt

# Create your views here.
def job_list(request):
    jobs = Job.objects.all()

    data = []
    for job in jobs:
        data.append({
            "id": job.id,
            "title": job.title,
            "description": job.description
        })
    
    return JsonResponse(data, safe=False)

@csrf_exempt
def create_job(request):
    if request.method == "POST":
        data = json.loads(request.body)

        title = data.get("title")
        description = data.get("description")

        if not title:
            return JsonResponse(
                {"error": "title is required"}, status = 400
            )

        job = Job.objects.create(title = title, description = description)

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
            "description": job.description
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