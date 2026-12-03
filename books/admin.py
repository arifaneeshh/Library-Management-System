from django.contrib import admin
from .models import Book,Member,Loan
# Register your models here.
admin.site.register(Book)
admin.site.register(Member)
admin.site.register(Loan)