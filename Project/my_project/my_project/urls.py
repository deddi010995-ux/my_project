from django.contrib import admin
from django.urls import path
from flights import views

urlpatterns = [
    # Вбудована адмінка Django
    path('admin/', admin.site.urls),
    
    # Головний перенаправлятор (визначає роль користувача)
    path('', views.index, name='index'),
    
    # Авторизація та вихід
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Панелі Диспетчера та Екіпажу
    path('manager/', views.manager_dashboard, name='manager_dashboard'),# Перевірте і виправте назву функції в кінці рядка:
    path('manager/updates/', views.manager_table_element, name='manager_table_updates'),
    path('audit-logs/', views.manager_logs_view, name='manager_logs'),

    path('client/', views.client_dashboard, name='client_dashboard'),
    
    # Керування статусами з алгоритму
    path('mission/<int:mission_id>/status/<str:action>/', views.change_status, name='change_status'),
]
