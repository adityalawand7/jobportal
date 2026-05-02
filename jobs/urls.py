from django.urls import path
from.views import job_list, create_job, job_details, delete_job, update_job

urlpatterns = [
    path('', job_list),
    path('create/', create_job),
    path('<int:job_id>/delete/', delete_job),
    path('<int:job_id>/update/', update_job),
    path('<int:job_id>/', job_details),
]
