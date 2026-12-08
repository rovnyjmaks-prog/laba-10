from django.contrib import admin
from .models import ActionLog, Pet


@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ('name', 'species', 'level', 'hunger', 'happiness', 'health', 'energy', 'cleanliness', 'is_sleeping')
    list_filter = ('species', 'is_sleeping')
    search_fields = ('name',)


@admin.register(ActionLog)
class ActionLogAdmin(admin.ModelAdmin):
    list_display = ('pet', 'action', 'message', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('pet__name', 'message')
