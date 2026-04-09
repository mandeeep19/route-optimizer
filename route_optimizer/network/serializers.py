from rest_framework import serializers
from .models import Node, Edge, RouteHistory

class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ['id', 'name']
        read_only_fields = ['id']

class EdgeSerializer(serializers.ModelSerializer):
    source = serializers.CharField(source='source.name')
    destination = serializers.CharField(source='destination.name')

    class Meta:
        model = Edge
        fields = ['id', 'source', 'destination', 'latency']

    def create(self, validated_data):
        source_name = validated_data.pop('source')['name']
        dest_name = validated_data.pop('destination')['name']
        source = Node.objects.get(name=source_name)
        destination = Node.objects.get(name=dest_name)
        return Edge.objects.create(source=source, destination=destination, **validated_data)

class RouteHistorySerializer(serializers.ModelSerializer):
    source = serializers.CharField(source='source.name')
    destination = serializers.CharField(source='destination.name')

    class Meta:
        model = RouteHistory
        fields = ['id', 'source', 'destination', 'total_latency', 'path', 'created_at']

class ShortestRouteSerializer(serializers.Serializer):
    source = serializers.CharField()
    destination = serializers.CharField()

class AddNodeSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=10)

class AddEdgeSerializer(serializers.Serializer):
    source = serializers.CharField()
    destination = serializers.CharField()
    latency = serializers.FloatField(min_value=0.1)