
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from books import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Login and Logout
    path('login/', auth_views.LoginView.as_view(
        template_name='registration/login.html'
    ), name='login'),

    path('logout/', auth_views.LogoutView.as_view(
        next_page='login'
    ), name='logout'),

    # Existing Library Pages
    path('', views.home, name='home'),
    path('books/', views.books_list, name='books'),
    path('members/', views.members_list, name='members'),
    path('issue-return/', views.issue_return, name='issue_return'),
    path('add-book/', views.add_book, name='add_book'),
    path('import-books/', views.import_books, name='import_books'),
    path('add-member/', views.add_member, name='add_member'),
]
