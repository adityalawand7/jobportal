from django.urls import path
from.views import job_list, create_job, job_details, delete_job, update_job, jobs_by_user, apply_to_job, applications_for_job, jobs_applied_by_user, update_application_status, job_list_page, job_detail_page, my_jobs_page, create_job_page
urlpatterns = [
    path('', job_list),
    path("page/", job_list_page),
    path('page/create/', create_job_page),
    path("page/my/<int:user_id>/", my_jobs_page),
    path("page/<int:job_id>/", job_detail_page),
    path('create/', create_job),
    path('apply/', apply_to_job),
    path("applications/<int:application_id>/status/", update_application_status),
    path('user/<int:user_id>/', jobs_by_user),
    path('applied/<int:user_id>/', jobs_applied_by_user),
    path('<int:job_id>/applications/', applications_for_job),
    path('<int:job_id>/delete/', delete_job),
    path('<int:job_id>/update/', update_job),
    path('<int:job_id>/', job_details),
]
