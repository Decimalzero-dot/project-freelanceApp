from django.urls import path
from . import views

app_name = 'market'

urlpatterns = [
   
    path('client/tasks/', views.client_tasks, name='client_tasks'),
    path('client/tasks/create/', views.create_task, name='create_task'),
    path('client/tasks/<int:pk>/edit/', views.edit_task, name='edit_task'),
    path('client/tasks/<int:pk>/delete/', views.delete_task, name='delete_task'),
    path('tasks/', views.browse_tasks, name='browse_tasks'),
    path('tasks/<int:task_id>/bid/', views.place_bid, name='place_bid'),
    path('bids/<int:bid_id>/award/', views.award_freelancer, name='award_freelancer'),
    
]