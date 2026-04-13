from django.urls import path

from api.views import DatasetDetailView, DatasetListView, DatasetUploadView, HealthView, RunDetailView, RunJobDetailView, RunJobListView, RunListView, RunStartView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("datasets/", DatasetListView.as_view(), name="dataset-list"),
    path("datasets/upload/", DatasetUploadView.as_view(), name="dataset-upload"),
    path("datasets/<str:dataset_id>/", DatasetDetailView.as_view(), name="dataset-detail"),
    path("runs/", RunListView.as_view(), name="run-list"),
    path("runs/start/", RunStartView.as_view(), name="run-start"),
    path("runs/<str:run_name>/", RunDetailView.as_view(), name="run-detail"),
    path("run-jobs/", RunJobListView.as_view(), name="run-job-list"),
    path("run-jobs/<str:job_id>/", RunJobDetailView.as_view(), name="run-job-detail"),
]
