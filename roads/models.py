from django.db import models
from django.contrib.auth.models import User
class Device(models.Model):
    node_id = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120, blank=True)
    api_key = models.CharField(max_length=128, blank=True)
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.node_id
class Telemetry(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="telemetry")
    recorded_at = models.DateTimeField(auto_now_add=True)
    vibration = models.FloatField(default=0)
    distance_cm = models.FloatField(null=True, blank=True)
    anomaly_score = models.FloatField(default=0)
    condition = models.CharField(max_length=20, default="normal")
    mode = models.CharField(max_length=10, default="AUTO")
    source = models.CharField(max_length=20, default="wokwi")
    payload = models.JSONField(default=dict, blank=True)
    class Meta: ordering = ["-recorded_at"]
