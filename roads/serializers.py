from rest_framework import serializers
from .models import Device, Telemetry
class TelemetrySerializer(serializers.ModelSerializer):
    node_id = serializers.CharField(source="device.node_id", read_only=True)
    class Meta:
        model = Telemetry
        fields = ["id","node_id","recorded_at","vibration","distance_cm","anomaly_score","condition","mode","source","payload"]
class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ["id","node_id","name","is_online","last_seen"]
