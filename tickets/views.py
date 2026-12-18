import os

import requests
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .broker import publish_event
from .cache_utils import get_cached_stats, invalidate_stats, set_cached_stats
from .models import Reply, Ticket
from .permissions import IsOwnerOrAdminOrReadOnly
from .serializers import ReplySerializer, TicketSerializer

REPORTS_URL = os.environ.get("REPORTS_URL", "http://reports:8001")


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok"})


class TicketListCreateView(APIView):
    permission_classes = [IsOwnerOrAdminOrReadOnly]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        items = Ticket.objects.all()

        q = request.query_params.get("q")
        if q:
            items = items.filter(subject__icontains=q)

        status_filter = request.query_params.get("status")
        if status_filter:
            items = items.filter(status=status_filter)

        return Response(TicketSerializer(items, many=True).data)

    def post(self, request):
        serializer = TicketSerializer(data=request.data)
        if serializer.is_valid():
            ticket = serializer.save(owner=request.user)
            invalidate_stats()
            publish_event("ticket.created", {"id": ticket.id, "subject": ticket.subject})
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        field, messages = next(iter(serializer.errors.items()))
        return Response(
            {"error": str(messages[0]), "field": field},
            status=status.HTTP_400_BAD_REQUEST,
        )


class TicketDetailView(APIView):
    permission_classes = [IsOwnerOrAdminOrReadOnly]

    def get(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)
        return Response(TicketSerializer(ticket).data)

    def patch(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)
        self.check_object_permissions(request, ticket)
        serializer = TicketSerializer(ticket, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            invalidate_stats()
            publish_event("ticket.updated", {"id": ticket.id})
            return Response(serializer.data)
        field, messages = next(iter(serializer.errors.items()))
        return Response(
            {"error": str(messages[0]), "field": field},
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)
        self.check_object_permissions(request, ticket)
        ticket.delete()
        invalidate_stats()
        publish_event("ticket.deleted", {"id": pk})
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReplyListCreateView(APIView):
    permission_classes = [IsOwnerOrAdminOrReadOnly]

    def get(self, request, ticket_id):
        ticket = get_object_or_404(Ticket, pk=ticket_id)
        return Response(ReplySerializer(ticket.replies.all(), many=True).data)

    def post(self, request, ticket_id):
        ticket = get_object_or_404(Ticket, pk=ticket_id)

        if ticket.status == "closed":
            return Response(
                {"error": "Нельзя ответить на закрытое обращение", "field": "status"},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = ReplySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(ticket=ticket)
            invalidate_stats()
            publish_event("reply.created", {"ticket_id": ticket.id})
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StatsView(APIView):
    """
    Лаба 5: кэш (X-Cache: HIT/MISS), вызов второго сервиса reports (503 если лежит).
    """

    def get(self, request):
        cached = get_cached_stats()
        if cached is not None:
            response = Response(cached)
            response["X-Cache"] = "HIT"
            return response

        tickets = list(Ticket.objects.values("id", "status"))
        try:
            r = requests.post(
                f"{REPORTS_URL}/report",
                json={"tickets": tickets},
                timeout=2,
            )
            r.raise_for_status()
            report = r.json()
        except requests.RequestException:
            return Response(
                {"error": "reports service unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        per_ticket = Ticket.objects.annotate(reply_count=Count("replies")).values(
            "id", "subject", "reply_count"
        )
        payload = {"summary": report, "tickets": list(per_ticket)}
        set_cached_stats(payload, timeout=60)

        response = Response(payload)
        response["X-Cache"] = "MISS"
        return response