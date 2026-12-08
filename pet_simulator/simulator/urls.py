from django.urls import path
from . import views

app_name = 'simulator'

urlpatterns = [
    path('', views.index, name='index'),
    path('stats/', views.stats, name='stats'),
    path('api/pet/<int:pet_id>/', views.pet_state, name='pet_state'),
    path('api/pet/<int:pet_id>/action/', views.pet_action, name='pet_action'),
    path('api/pets/create/', views.create_pet, name='create_pet'),
]
