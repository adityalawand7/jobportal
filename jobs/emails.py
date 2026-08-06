import threading
from django.core.mail import send_mail
from django.conf import settings


def send_async_email(subject, message, recipient_list):
    """Send an email asynchronously using a background thread."""
    thread = threading.Thread(
        target=send_mail,
        args=(subject, message, settings.DEFAULT_FROM_EMAIL, recipient_list),
        kwargs={'fail_silently': True}
    )
    thread.start()


def send_application_received_email(job, applicant):
    """Notify the employer when someone applies to their job."""
    employer = job.created_by
    subject = f"New Application: {job.title}"
    message = (
        f"Hello {employer.username},\n\n"
        f"{applicant.username} has applied to your job posting \"{job.title}\".\n\n"
        f"Log in to your dashboard to review their application.\n\n"
        f"- Job Portal Team"
    )
    recipient_list = [employer.email] if employer.email else []
    if recipient_list:
        send_async_email(subject, message, recipient_list)


def send_status_update_email(application):
    """Notify the applicant when their application status changes."""
    applicant = application.applicant
    job = application.job
    status = application.status
    subject = f"Application Update: {job.title}"
    message = (
        f"Hello {applicant.username},\n\n"
        f"Your application for \"{job.title}\" has been updated.\n\n"
        f"New Status: {status.upper()}\n\n"
    )
    if status == "shortlisted":
        message += "Congratulations! You have been shortlisted for this position.\n\n"
    elif status == "rejected":
        message += "We appreciate your interest. Keep applying to other opportunities.\n\n"

    message += "- Job Portal Team"
    recipient_list = [applicant.email] if applicant.email else []
    if recipient_list:
        send_async_email(subject, message, recipient_list)
