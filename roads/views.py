import os, secrets
from django.http import JsonResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from .models import Device, Telemetry
from .serializers import DeviceSerializer, TelemetrySerializer

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status":"ok","framework":"Django","database":"configured","simulator":"Raspberry Pi Pico W"})

@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(username=request.data.get("username"), password=request.data.get("password"))
    if not user: return Response({"detail":"Invalid username or password"}, status=401)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"access_token":token.key,"token_type":"token"})

@api_view(["GET","POST"])
@permission_classes([AllowAny])
def devices(request):
    if request.method == "GET": return Response(DeviceSerializer(Device.objects.all(),many=True).data)
    node_id = request.data.get("node_id")
    if not node_id: return Response({"detail":"node_id is required"},status=400)
    obj, created = Device.objects.get_or_create(node_id=node_id, defaults={"name":request.data.get("name","")})
    if not obj.api_key:
        obj.api_key = secrets.token_urlsafe(32); obj.save()
    return Response({"device":DeviceSerializer(obj).data,"api_key":obj.api_key},status=201 if created else 200)

@api_view(["POST","GET"])
@permission_classes([AllowAny])
def telemetry(request):
    if request.method == "GET":
        qs = Telemetry.objects.select_related("device").order_by("-recorded_at")[:200]
        device_id = request.query_params.get("device_id")
        if device_id:
            qs = qs.filter(device__id=device_id)
        node_id = request.query_params.get("node_id")
        if node_id:
            qs = qs.filter(device__node_id=node_id)
        return Response(TelemetrySerializer(qs, many=True).data)

    key = request.headers.get("X-API-Key", "")
    node_id = str(request.data.get("node_id", "NODE_001"))[:40]
    device, _ = Device.objects.get_or_create(node_id=node_id, defaults={"name": node_id})
    if device.api_key and key and device.api_key != key:
        return Response({"detail": "Invalid device API key"}, status=403)

    payload = request.data
    raw_score = payload.get("anomaly_score")
    if raw_score is None:
        raw_score = float(payload.get("health_score", 0) or 0) / 100.0
    score = max(0.0, min(1.0, float(raw_score or 0)))
    supplied_status = str(payload.get("status", "")).lower()
    condition = supplied_status if supplied_status in {"normal", "warning", "critical"} else ("critical" if score >= .75 else "warning" if score >= .40 else "normal")
    mode = str(payload.get("mode", "AUTO")).upper()
    if mode not in {"AUTO", "MANUAL"}: mode = "AUTO"

    device.is_online = True
    device.name = str(payload.get("name", device.name or node_id))[:120]
    device.last_seen = timezone.now()
    device.save(update_fields=["is_online", "name", "last_seen"])
    item = Telemetry.objects.create(
        device=device,
        vibration=float(payload.get("vibration", 0) or 0),
        distance_cm=payload.get("distance_cm"),
        anomaly_score=score,
        condition=condition,
        mode=mode,
        source=str(payload.get("source", "wokwi"))[:20],
        payload=payload,
    )
    return Response({"accepted": True, "id": item.id, "condition": condition, "mode": mode}, status=201)

@api_view(["GET"])
@permission_classes([AllowAny])
def analytics(request):
    from django.db.models import Avg, Count
    agg=Telemetry.objects.aggregate(total=Count("id"),average_anomaly=Avg("anomaly_score"))
    return Response({"total_readings":agg["total"] or 0,"average_anomaly":agg["average_anomaly"] or 0,
        "devices":DeviceSerializer(Device.objects.all(),many=True).data})
