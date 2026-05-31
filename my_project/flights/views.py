from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import MissionRequest, StatusLog

def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    if request.method == 'POST':
        username_input = request.POST.get('username')
        password_input = request.POST.get('password')
        user = authenticate(request, username=username_input, password=password_input)
        if user is not None:
            login(request, user)
            return redirect('index')
        else:
            return render(request, 'login.html', {'error': 'Неправильний логін або пароль'})
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required(login_url='login')
def manager_dashboard(request):
    if not request.user.is_staff:
        return redirect('index')
    missions = MissionRequest.objects.all()
    logs = StatusLog.objects.all()[:30]
    return render(request, 'manager_dashboard.html', {'missions': missions, 'logs': logs})

@login_required(login_url='login')
def manager_table_element(request):
    if not request.user.is_staff:
        return redirect('index')
    missions = MissionRequest.objects.all()
    logs = StatusLog.objects.all()[:30]
    return render(request, 'partials/manager_table.html', {'missions': missions, 'logs': logs})

@login_required(login_url='login')
def index(request):
    if request.user.is_staff:
        return redirect('manager_dashboard')
    else:
        return redirect('client_dashboard')

@login_required(login_url='login')
def client_dashboard(request):
    # Пошук найсвіжішої незавершеної добової місії екіпажу
    mission = MissionRequest.objects.filter(crew=request.user).exclude(status='completed').order_by('-id').first()
    
    if mission:
        mission.refresh_from_db() # Примусово оновлюємо стан прямо з бази даних
        
    # =========================================================================
    # ЕКРАН 1: Первинна «Добова заявка» (якщо об'єкта в базі ще взагалі немає)
    # =========================================================================
    if not mission:
        if request.method == 'POST':
            action = request.POST.get('action')
            if action == 'submit_request': 
                mission = MissionRequest.objects.create(
                    crew=request.user,
                    bkp=request.POST.get('bkp'),
                    department=request.POST.get('department'),
                    uav_board=request.POST.get('uav_board'),
                    video_frequency=request.POST.get('video_frequency'),
                    control_frequency=request.POST.get('control_frequency'),
                    location=request.POST.get('location'),
                    working_radius=request.POST.get('working_radius'),
                    working_height=request.POST.get('working_height'),
                    contact_person=request.POST.get('contact_person'),
                    status='inactive' 
                )
                return redirect('client_dashboard')
        return render(request, 'client_form.html')
        
    # =========================================================================
    # ЕКРАН 2: Повне редагування форми картки поточної заявки з екрана БГ 1
    # =========================================================================
    if request.GET.get('view') == 'edit_card':
        if request.method == 'POST':
            # Зчитуємо та перезаписуємо абсолютно всі поля поточної добової заявки
            mission.bkp = request.POST.get('bkp')
            mission.uav_board = request.POST.get('uav_board')
            mission.department = request.POST.get('department')
            mission.video_frequency = request.POST.get('video_frequency')
            mission.control_frequency = request.POST.get('control_frequency')
            mission.location = request.POST.get('location')
            mission.working_radius = request.POST.get('working_radius')
            mission.working_height = request.POST.get('working_height')
            mission.contact_person = request.POST.get('contact_person')
            mission.save() # Зберігаємо оновлені дані в db.sqlite3
            
            # Створюємо технічний запис у лог для керівника про зміну параметрів
            StatusLog.objects.create(
                mission=mission,
                operator=request.user,
                old_status=mission.get_status_display(),
                new_status=mission.get_status_display(),
                details=f"Екіпаж вніс зміни в параметри добової заявки"
            )
            return redirect('client_dashboard')
        return render(request, 'client_scenarios/edit_card.html', {'mission': mission})

    # =========================================================================
    # ЕКРАН 3: Динамічні сценарії залежно від поточного СТАТУСУ борта
    # =========================================================================
    
    # Стан: Активний бойовий виліт (Небо по цілі) — має найвищий пріоритет
    if mission.status == 'combat_flight':
        view = request.GET.get('view')
        if view == 'combat_success': 
            return render(request, 'client_scenarios/combat_success.html', {'mission': mission})
        return render(request, 'client_scenarios/combat_active.html', {'mission': mission})
        
    # Стан: Триває тренувальний виліт (НТП)
    elif mission.status == 'ntp_flight':
        return render(request, 'client_scenarios/ntp_active.html', {'mission': mission})
        
    # Стан: Аварійний стан (Не БГ)
    elif mission.status == 'not_ready':
        return render(request, 'client_scenarios/not_ready_active.html', {'mission': mission})

    # Стан: Борт у бойовій готовності (БГ 1) — Головний пульт управління екіпажу
    elif mission.status == 'bg1':
        view = request.GET.get('view')
        if view == 'form_combat': 
            return render(request, 'client_scenarios/form_combat.html', {'mission': mission})
        elif view == 'form_not_ready': 
            return render(request, 'client_scenarios/form_not_ready.html', {'mission': mission})
        return render(request, 'client_scenarios/bg1_dashboard.html', {'mission': mission})

    # Стан: Заявку прийнято, чергування ще не активовано
    elif mission.status == 'inactive':
        return render(request, 'client_scenarios/daily_request_ready.html', {'mission': mission})
        
    return render(request, 'client_dashboard.html', {'mission': mission})

@login_required(login_url='login')
def change_status(request, mission_id, action):
    mission = get_object_or_404(MissionRequest, id=mission_id)
    if not request.user.is_staff and mission.crew != request.user:
        return redirect('index')
        
    old_status_display = mission.get_status_display()
    details_text = ""
    
    if action == 'start_duty': 
        mission.status = 'bg1'
        mission.actual_start_time = timezone.now()
        details_text = "Екіпаж розпочав чергування (Перехід в БГ 1)"
        
    elif action == 'go_ntp': 
        mission.status = 'ntp_flight'
        details_text = "Зліт НТП (Тренувальний виліт)"
        
    elif action == 'go_combat': 
        mission.status = 'combat_flight'
        mission.target_number = request.POST.get('target_number', 'Не вказано')
        mission.position_list = request.POST.get('position_list', 'Не вказано')
        details_text = f"Виліт Небо по цілі. Ціль: {mission.target_number}, Позиція: {mission.position_list}"
        
    elif action == 'go_not_ready': 
        mission.status = 'not_ready'
        mission.not_ready_reason = request.POST.get('reason', 'Не вказано')
        mission.recovery_time = request.POST.get('recovery_time', 'Не вказано')
        details_text = f"Перехід в Не БГ. Причина: {mission.not_ready_reason}. Час відновлення: {mission.recovery_time}"
        
    elif action == 'back_to_bg1': 
        mission.status = 'bg1'
        mission.target_number = None
        mission.position_list = None
        details_text = f"Повернення в стан БГ 1 (Дія: {request.POST.get('sub_action', 'Успішно')})"
        
    elif action == 'land_ground': 
        mission.status = 'bg1'
        mission.target_number = None
        mission.position_list = None
        details_text = "Посадка успішна (ЗЕМЛЯ). Повернення в БГ 1."
        
    elif action == 'land_lost': 
        mission.status = 'bg1'
        mission.target_number = None
        mission.position_list = None
        details_text = "⚠️ Фиксація події: ВТРАТА БОРТА. Повернення в БГ 1."
        
    elif action == 'finish': 
        mission.status = 'completed'
        details_text = "Чергування завершено, зміну закрито"
        
    mission.save()
    
    StatusLog.objects.create(
        mission=mission,
        operator=request.user,
        old_status=old_status_display,
        new_status=mission.get_status_display(),
        details=details_text
    )
    return redirect('client_dashboard')
