from django.contrib import admin

from .models import Listing


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):   
    list_display = ['title', 'kind', 'region', 'price', 'phone', 'owner', 'created']
    list_filter = ['kind', 'region']
    search_fields = ['title', 'phone'] 
