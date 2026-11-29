"""Read-only DRF interface for uncached educational dataset adapters."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from data.external_exams import ADAPTERS, SourceError, fetch_source


class ExternalExamProvidersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"providers": list(ADAPTERS), "cache_enabled": False,
                         "note": "Some providers expose metadata or archives, not ready exam questions."})


class ExternalExamSourceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, provider):
        try:
            try:
                limit = int(request.query_params.get("limit", "10"))
                offset = int(request.query_params.get("offset", "0"))
            except (ValueError, TypeError):
                return Response({"detail": "limit and offset must be integers"}, status=400)
            result = fetch_source(provider, limit=limit, offset=offset,
                                  level=request.query_params.get("level", ""))
            return Response(result)
        except SourceError as exc:
            return Response({"detail": str(exc), "provider": provider}, status=exc.status)
