from django.shortcuts import render, get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Node, Edge, RouteHistory
from .serializers import NodeSerializer, EdgeSerializer, RouteHistorySerializer, ShortestRouteSerializer, AddEdgeSerializer, AddNodeSerializer
import heapq
from django.utils import timezone
from django.db import IntegrityError
import logging 

logger = logging.getLogger(__name__)

# Create your views here.

@api_view(['POST'])
def add_node(request):
    logger.info(f"Received request to add node with data: {request.data}")
    serializer = AddNodeSerializer(data=request.data)
    
    if serializer.is_valid():
        name = serializer.validated_data['name']
        
        # Check if node already exists
        if Node.objects.filter(name=name).exists():
            logger.warning(f"Attempted to add duplicate node with name: {name}")
            return Response({"msg": "Node with this name already exists"}, status=status.HTTP_400_BAD_REQUEST)
    
        try:
            node = Node.objects.create(name=name)
            logger.info(f"Node added successfully with ID: {node.id}")
            return Response({
                "id": node.id, 
                "name": node.name, 
                "msg": "Node added successfully"
            }, status=status.HTTP_201_CREATED)
        except IntegrityError as e:
            logger.error(f"Integrity error while adding node: {str(e)}")
            return Response({
                "msg": "Node with this name already exists"
            }, status=status.HTTP_400_BAD_REQUEST)
    else:
        logger.error(f"Invalid data received for adding node: {serializer.errors}")
        error_msg = serializer.errors.get('name', ['Invalid data'])[0] if 'name' in serializer.errors else 'Invalid request'
        return Response({
            "msg": str(error_msg)
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def add_edge(request):
    logger.info(f"Received request to add edge with data: {request.data}")
    serializer = AddEdgeSerializer(data=request.data)
    if serializer.is_valid():
        source_name = serializer.validated_data['source']
        dest_name = serializer.validated_data['destination']
        latency = serializer.validated_data['latency']
        try:
            source = Node.objects.get(name=source_name)
            destination = Node.objects.get(name=dest_name)
        except Node.DoesNotExist:
            logger.error(f"Node not found for edge addition: {request.data}")
            return Response({
                "msg": "Source or destination node not found"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if Edge.objects.filter(source=source, destination=destination).exists():
            logger.warning(f"Attempted to add duplicate edge: {request.data}")
            return Response({
                "msg": "Edge already exists"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            edge = Edge.objects.create(source=source, destination=destination, latency=latency)
            logger.info(f"Edge added successfully with ID: {edge.id}")
            return Response({
                "id": edge.id, 
                "source": edge.source.name, 
                "destination": edge.destination.name, 
                "latency": edge.latency, 
                "msg": "Edge added successfully"
            }, status=status.HTTP_201_CREATED)
        except IntegrityError as e:
            logger.error(f"Integrity error while adding edge: {str(e)}")
            return Response({
                "msg": "Error creating edge"
            }, status=status.HTTP_400_BAD_REQUEST)
    
    logger.error(f"Invalid data received for adding edge: {serializer.errors}")
    error_msg = list(serializer.errors.values())[0][0] if serializer.errors else 'Invalid request'
    return Response({
        "msg": str(error_msg)
    }, status=status.HTTP_400_BAD_REQUEST)

def short_test_path(source, destination):
    nodes = {node.name: node for node in Node.objects.all()}
    if source not in nodes or destination not in nodes:
        return None, None
    graph = {node.name: [] for node in nodes.values()}
    for edge in Edge.objects.all():
        graph[edge.source.name].append((edge.destination.name, edge.latency))
    distances = {node: float('inf') for node in graph}
    distances[source] = 0
    previous = {node: None for node in graph}
    pq = [(0, source)]
    while pq:
        current_distance, current_node = heapq.heappop(pq)
        if current_distance > distances[current_node]:
            continue
        for neighbor, weight in graph[current_node]:
            distance = current_distance + weight
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                previous[neighbor] = current_node
                heapq.heappush(pq, (distance, neighbor))
    if distances[destination] == float('inf'):
        return None, None
    path = []
    current = destination
    while current is not None:
        path.append(current)
        current = previous[current]
    path.reverse()
    return distances[destination], path

@api_view(['POST'])
def shortest_route(request):
    logger.info(f"Received request to find shortest route with data: {request.data}")
    serializer = ShortestRouteSerializer(data=request.data)
    if serializer.is_valid():
        source = serializer.validated_data['source']
        dest = serializer.validated_data['destination']
        logger.info(f"Finding shortest path from {source} to {dest}")
        total_latency, path = short_test_path(source, dest)
        if path is None:
            logger.warning(f"No path found between {source} and {dest}")
            return Response({"msg": f"No path exists between {source} and {dest}"}, status=status.HTTP_404_NOT_FOUND)
        # Save to history
        source_node = Node.objects.get(name=source)
        dest_node = Node.objects.get(name=dest)
        RouteHistory.objects.create(source=source_node, destination=dest_node, total_latency=total_latency, path=path)
        logger.info(f"Route found successfully: {path} with latency {total_latency}")
        return Response({"total_latency": total_latency, "path": path}, status=status.HTTP_200_OK)
    logger.error(f"Invalid data received for shortest route: {serializer.errors}")
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def route_history(request):
    logger.info(f"Received request to fetch route history with filters: source={request.query_params.get('source')}, destination={request.query_params.get('destination')}")
    queryset = RouteHistory.objects.all()
    source = request.query_params.get('source')
    destination = request.query_params.get('destination')
    limit = request.query_params.get('limit')
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    if source:
        try:
            source_node = Node.objects.get(name=source)
            queryset = queryset.filter(source=source_node)
            logger.info(f"Filtered by source node: {source}")
        except Node.DoesNotExist:
            logger.error(f"Source node not found: {source}")
            return Response({"msg": "Source node not found"}, status=status.HTTP_400_BAD_REQUEST)
    if destination:
        try:
            dest_node = Node.objects.get(name=destination)
            queryset = queryset.filter(destination=dest_node)
            logger.info(f"Filtered by destination node: {destination}")
        except Node.DoesNotExist:
            logger.error(f"Destination node not found: {destination}")
            return Response({"msg": "Destination node not found"}, status=status.HTTP_400_BAD_REQUEST)
    if date_from:
        queryset = queryset.filter(created_at__gte=date_from)
        logger.info(f"Filtered by date_from: {date_from}")
    if date_to:
        queryset = queryset.filter(created_at__lte=date_to)
        logger.info(f"Filtered by date_to: {date_to}")
    if limit:
        try:
            limit = int(limit)
            queryset = queryset[:limit]
            logger.info(f"Limited results to: {limit}")
        except ValueError:
            logger.error(f"Invalid limit value: {limit}")
            return Response({"msg": "Invalid limit"}, status=status.HTTP_400_BAD_REQUEST)
    serializer = RouteHistorySerializer(queryset, many=True)
    logger.info(f"Route history fetched successfully. Total records: {len(queryset)}")
    return Response(serializer.data, status=status.HTTP_200_OK)

# Optional APIs
@api_view(['GET'])
def list_nodes(request):
    logger.info("request received to list all nodes")
    nodes = Node.objects.all()
    serializer = NodeSerializer(nodes, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def list_edges(request):
    logger.info("request received to list all edges")
    edges = Edge.objects.all()
    serializer = EdgeSerializer(edges, many=True)
    return Response(serializer.data)

@api_view(['DELETE'])
def delete_node(request, pk):
    logger.info(f"request received to delete node with id : {pk}")
    try:
        node = Node.objects.get(pk=pk)
        node.delete()
        logger.info(f"Node with id {pk} deleted successfully")
        return Response({"message": "Node deleted"}, status=status.HTTP_204_NO_CONTENT)
    except Node.DoesNotExist:
        logger.error(f"Node not found with id: {pk}")
        return Response({"msg": "Node not found"}, status=status.HTTP_404_NOT_FOUND)

@api_view(['DELETE'])
def delete_edge(request, pk):
    logger.info(f"request received to delete edge for id : {pk}")
    try:
        edge = Edge.objects.get(pk=pk)
        edge.delete()
        logger.info(f"Edge with id {pk} deleted successfully")
        return Response({"message": "Edge deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
    except Edge.DoesNotExist:
        logger.error(f"Edge not found with id: {pk}")
        return Response({"msg": "Edge not found"}, status=status.HTTP_404_NOT_FOUND)