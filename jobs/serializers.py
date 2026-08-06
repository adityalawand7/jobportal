from rest_framework import serializers
from .models import Job, Application


class JobSerializer(serializers.ModelSerializer):
    """
    Converts Job model instances to/from JSON.
    
    ModelSerializer auto-generates fields from the model.
    'created_by_username' is a read-only extra field that pulls
    the username from the related User object.
    """
    created_by_username = serializers.CharField(
        source='created_by.username',
        read_only=True
    )

    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'location',
            'employment_type', 'created_at', 'created_by',
            'created_by_username'
        ]
        read_only_fields = ['id', 'created_at']


class JobCreateSerializer(serializers.Serializer):
    """Used to document what the 'create job' API expects as input."""
    title = serializers.CharField()
    description = serializers.CharField(required=False)
    created_by_id = serializers.IntegerField()


class ApplicationSerializer(serializers.ModelSerializer):
    """Serializer for Application model — includes nested applicant info."""
    applicant_username = serializers.CharField(
        source='applicant.username',
        read_only=True
    )
    job_title = serializers.CharField(
        source='job.title',
        read_only=True
    )

    class Meta:
        model = Application
        fields = [
            'id', 'job', 'job_title', 'applicant',
            'applicant_username', 'status'
        ]
        read_only_fields = ['id']


class ApplyToJobSerializer(serializers.Serializer):
    """Documents the input for applying to a job."""
    job_id = serializers.IntegerField()
    applicant_id = serializers.IntegerField()


class UpdateStatusSerializer(serializers.Serializer):
    """Documents the input for updating application status."""
    employer_id = serializers.IntegerField()
    status = serializers.ChoiceField(
        choices=['applied', 'shortlisted', 'rejected']
    )
