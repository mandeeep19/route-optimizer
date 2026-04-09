from django.urls import path
from . import views

urlpatterns = [
    path('nodes/', views.add_node, name='add_node'),
    path('edges/', views.add_edge, name='add_edge'),
    path('routes/shortest/', views.shortest_route, name='shortest_route'),
    path('routes/history/', views.route_history, name='route_history'),
    
    # optional apis
    path('nodes/list/', views.list_nodes, name='list_nodes'),
    path('edges/list/', views.list_edges, name='list_edges'),
    path('nodes/<int:pk>/', views.delete_node, name='delete_node'),
    path('edges/<int:pk>/', views.delete_edge, name='delete_edge'),
]