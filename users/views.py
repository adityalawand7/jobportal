import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from .models import Profile
from django.contrib import messages

# Create your views here.
@csrf_exempt
def register_user(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST method allowed"}, status=405
        )
    
    data = json.loads(request.body)

    username = data.get("username")
    password = data.get("password")
    role = data.get("role")

    if not username or not password or not role:
        return JsonResponse(
            {"error": "username, password and role are required"}, status=400
        )
    
    if role not in ["employee", "employer"]:
        return JsonResponse(
            {"error": "Invalid role"},
            status=400
        )
    if User.objects.filter(username=username).exists():
        return JsonResponse(
            {"error": "Username already exists"},
            status=400
        )

    user = User.objects.create_user(
        username=username,
        password=password
    )

    Profile.objects.create(
        user=user,
        role=role
    )

    return JsonResponse({
        "message": "User registered successfully",
        "user_id": user.id,
        "username": user.username,
        "role": role
    })

@csrf_exempt
def login_user(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST method allowed"}, status=405
        )
    
    data = json.loads(request.body)

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return JsonResponse(
            {"error": "username and password are required"},
            status=400
        )
    
    user = authenticate(
        username=username,
        password=password
    )

    if user is None:
        return JsonResponse(
            {"error": "Invalid username or password"},
            status=401
        )

    profile = Profile.objects.get(user=user)

    return JsonResponse(
        {
        "message": "Login successful",
        "user_id": user.id,
        "username": user.username,
        "role": profile.role
        }
    )

def login_page(request):
    if request.method == "GET":
        return render(request, "users/login.html")

    username = request.POST.get("username")
    password = request.POST.get("password")

    user = authenticate(
        username=username,
        password=password
    )

    if user is None:
        return render(
            request,
            "users/login.html",
            {"error": "Invalid username or password"}
        )

    profile = Profile.objects.get(user=user)

    login(request, user)

    if profile.role == "employer":
        return redirect(f"/jobs/page/my/{user.id}/")

    return redirect("/jobs/page/")

def logout_user(request):
    logout(request)
    return redirect("/users/login/page/")

def profile_page(request):
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    profile = Profile.objects.get(user=request.user)

    return render(
        request,
        "users/profile.html",
        {
            "profile": profile
        }
    )

def edit_profile_page(request):
    if not request.user.is_authenticated:
        return redirect("/users/login/page/")

    profile = Profile.objects.get(user=request.user)

    if request.method == "GET":
        return render(
            request,
            "users/edit_profile.html",
            {
                "profile": profile
            }
        )

    profile.phone_number = request.POST.get("phone_number", "")
    profile.location = request.POST.get("location", "")
    profile.bio = request.POST.get("bio", "")

    if 'resume' in request.FILES:
        profile.resume = request.FILES['resume']

    if profile.role == "employee":
        profile.date_of_birth = request.POST.get("date_of_birth") or None

    if profile.role == "employer":
        profile.company_name = request.POST.get("company_name", "")
        profile.designation = request.POST.get("designation", "")

    profile.save()

    messages.success(request, "Profile updated successfully")

    return redirect("/users/profile/")