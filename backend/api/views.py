from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.serializers import DatasetUploadSerializer, RunRequestSerializer
from api.run_jobs import get_run_job, list_run_jobs, start_run_job
from api.services import DatasetValidationError, get_dataset, get_run, list_datasets, list_runs, save_uploaded_dataset, start_run


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok"})


class DatasetListView(APIView):
    def get(self, request):
        return Response({"datasets": list_datasets()})


class DatasetUploadView(APIView):
    def post(self, request):
        serializer = DatasetUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dataset = save_uploaded_dataset(
                uploaded_file=serializer.validated_data["file"],
                requested_name=serializer.validated_data.get("name", ""),
            )
        except DatasetValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(dataset, status=status.HTTP_201_CREATED)


class DatasetDetailView(APIView):
    def get(self, request, dataset_id: str):
        try:
            dataset = get_dataset(dataset_id)
        except Http404 as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except DatasetValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(dataset)


class RunListView(APIView):
    def get(self, request):
        return Response({"runs": list_runs()})


class RunStartView(APIView):
    def post(self, request):
        serializer = RunRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            if serializer.validated_data.get("async_mode", False):
                run = start_run_job(
                    dataset_id=serializer.validated_data["dataset_id"],
                    run_label=serializer.validated_data.get("run_label", ""),
                )
            else:
                run = start_run(
                    dataset_id=serializer.validated_data["dataset_id"],
                    run_label=serializer.validated_data.get("run_label", ""),
                )
        except Http404 as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except DatasetValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(run, status=status.HTTP_202_ACCEPTED if serializer.validated_data.get("async_mode", False) else status.HTTP_201_CREATED)


class RunDetailView(APIView):
    def get(self, request, run_name: str):
        try:
            run = get_run(run_name)
        except Http404 as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)

        return Response(run)


class RunJobListView(APIView):
    def get(self, request):
        active_only = request.query_params.get("active_only", "false").lower() == "true"
        return Response({"jobs": list_run_jobs(active_only=active_only)})


class RunJobDetailView(APIView):
    def get(self, request, job_id: str):
        try:
            job = get_run_job(job_id)
        except Http404 as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)

        return Response(job)
