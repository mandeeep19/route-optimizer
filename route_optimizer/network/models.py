from django.db import models
from django.core.validators import MinValueValidator

class Node(models.Model):
    name = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.name
    
class Edge(models.Model):
    source = models.ForeignKey(Node, on_delete=models.CASCADE, related_name='source_edge')
    destination = models.ForeignKey(Node, on_delete=models.CASCADE, related_name='destination_edge')
    latency = models.FloatField(validators=[MinValueValidator(0.1)])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.source} -> {self.destination} : {self.latency}"
    
    class Meta:
        unique_together = ('source', 'destination')
    
class RouteHistory(models.Model):
    source = models.ForeignKey(Node, on_delete=models.CASCADE, related_name='route_source')
    destination = models.ForeignKey(Node, on_delete=models.CASCADE, related_name='route_destination')
    total_latency = models.FloatField()
    path = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.source} -> {self.destination} ({self.total_latency})"
    