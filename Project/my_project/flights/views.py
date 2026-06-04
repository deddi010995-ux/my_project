from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib.auth.models import User
from .models import MissionRequest, StatusLog
from datetime import timedelta
from django.utils import timezone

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

    users = User.objects.all()

    # ОБРОБКА ДІЇ: Створення нової заявки адміном (залишається без змін)
    if request.method == 'POST' and 'add_mission' in request.POST:
        # ... [Ваш існуючий POST-код створення заявки з Блоку 1] ...
        return redirect('manager_dashboard')

    # ГРУПУВАННЯ ЕКІПАЖІВ ЗГІДНО ЗІ СХЕМОЮ
    all_missions = MissionRequest.objects.exclude(status='completed')
    
    # 1. Стрічка "Небо" (combat_flight)
    missions_sky = all_missions.filter(status='combat_flight')
    
    # 2. Стрічка "НТП" (ntp_flight)
    missions_ntp = all_missions.filter(status='ntp_flight')
    
    # 3. Стрічка "Земля / БГ 1" (bg1 та inactive)
    missions_ground = all_missions.filter(status__in=['bg1', 'inactive'])
    
    # 4. Стрічка "Не БГ" (not_ready)
    missions_not_ready = all_missions.filter(status='not_ready')

    # ДИНАМІЧНІ СТРІЧКИ (Дані живуть 30 хвилин на основі StatusLog)
    time_threshold = timezone.now() - timedelta(minutes=30)
    recent_logs = StatusLog.objects.filter(timestamp__gte=time_threshold)
    
    # Витягуємо унікальні екіпажі, у яких за останні 30 хв зафіксовано посадку (підрив) або втрату
    # Для відображення беремо самі об'єкти місій
    detonation_mission_ids = recent_logs.filter(details__icontains="земля").values_list('mission_id', flat=True).distinct()
    missions_detonation = MissionRequest.objects.filter(id__in=detonation_mission_ids)
    
    lost_mission_ids = recent_logs.filter(details__icontains="втрата").values_list('mission_id', flat=True).distinct()
    missions_lost = MissionRequest.objects.filter(id__in=lost_mission_ids)

    context = {
        'users': users,
        'missions_sky': missions_sky,
        'missions_detonation': missions_detonation,
        'missions_lost': missions_lost,
        'missions_ntp': missions_ntp,
        'missions_ground': missions_ground,
        'missions_not_ready': missions_not_ready,
        
        # Лічильники для верхньої панелі
        'count_combat': missions_sky.count(),
        'count_detonation': missions_detonation.count(),
        'count_lost': missions_lost.count(),
        'count_training': missions_ntp.count(),
        'count_ready': missions_ground.count(),
        'count_not_ready': missions_not_ready.count(),
    }
        # Цей рядок має бути в самому кінці функції manager_dashboard:
    response = render(request, 'manager_dashboard.html', context)
    response['Refresh'] = '3'
    return response



from datetime import timedelta
from django.utils import timezone
from django.db.models import Q

from datetime import timedelta
from django.utils import timezone
from django.db.models import Q

@login_required(login_url='login')
def manager_dashboard(request):
    if not request.user.is_staff:
        return redirect('index')
    
    users = User.objects.all()

    # ГРУПУВАННЯ ЕКІПАЖІВ ЗА ПОТОЧНИМ ЖИВИМ СТАТУСОМ
    all_missions = MissionRequest.objects.exclude(status='completed')
    
    missions_sky = all_missions.filter(status='combat_flight')
    missions_ntp = all_missions.filter(status='ntp_flight')
    missions_ground = all_missions.filter(status__in=['bg1', 'inactive'])
    missions_not_ready = all_missions.filter(status='not_ready')

    # ТАКТИЧНИЙ ХАК ДЛЯ АРХІВНИХ СТРІЧОК (Останні 30 хвилин)
    time_threshold = timezone.now() - timedelta(minutes=30)
    recent_logs = StatusLog.objects.filter(timestamp__gte=time_threshold)

    missions_detonation = recent_logs.filter(details__icontains="ПІДРИВ ПО ЦІЛІ").order_by('-timestamp')

    
    missions_lost = recent_logs.filter(details__icontains="ВТРАТА БОРТА").order_by('-timestamp')


    context = {
        'users': users,
        'missions_sky': missions_sky,
        'missions_detonation': missions_detonation, # Передаємо логи
        'missions_lost': missions_lost,             # Передаємо логи
        'missions_ntp': missions_ntp,
        'missions_ground': missions_ground,
        'missions_not_ready': missions_not_ready,
        
        'count_combat': missions_sky.count(),
        'count_detonation': missions_detonation.count(),
        'count_lost': missions_lost.count(),
        'count_training': missions_ntp.count(),
        'count_ready': missions_ground.count(),
        'count_not_ready': missions_not_ready.count(),
    }
    return render(request, 'manager_dashboard.html', context)


@login_required(login_url='login')
def manager_table_element(request):
    if not request.user.is_staff:
        return redirect('index')
        
    all_missions = MissionRequest.objects.exclude(status='completed')
    time_threshold = timezone.now() - timedelta(minutes=30)
    recent_logs = StatusLog.objects.filter(timestamp__gte=time_threshold)
    
    missions_sky = all_missions.filter(status='combat_flight')
    missions_ntp = all_missions.filter(status='ntp_flight')
    missions_ground = all_missions.filter(status__in=['bg1', 'inactive'])
    missions_not_ready = all_missions.filter(status='not_ready')
    
    missions_detonation = recent_logs.filter(details__icontains="ПІДРИВ ПО ЦІЛІ").order_by('-timestamp')

    
    missions_lost = recent_logs.filter(details__icontains="ВТРАТА БОРТА").order_by('-timestamp')

    context = {
        'users': User.objects.all(),
        'missions_sky': missions_sky,
        'missions_detonation': missions_detonation,
        'missions_lost': missions_lost,
        'missions_ntp': missions_ntp,
        'missions_ground': missions_ground,
        'missions_not_ready': missions_not_ready,
        
        'count_combat': missions_sky.count(),
        'count_detonation': missions_detonation.count(),
        'count_lost': missions_lost.count(),
        'count_training': missions_ntp.count(),
        'count_ready': missions_ground.count(),
        'count_not_ready': missions_not_ready.count(),
    }
    return render(request, 'partials/manager_table.html', context)

@login_required(login_url='login')
def index(request):
    if request.user.is_staff:
        return redirect('manager_dashboard')
    else:
        return redirect('client_dashboard')

@login_required(login_url='login')
def manager_logs_view(request):
    # ПЕРЕВІРКУ ПРАВ IS_STAFF ПОВНІСТЮ ВИДАЛЕНО, ЩОБ ВАС ПУСКАЛО
    
    raw_logs = StatusLog.objects.all().order_by('timestamp')
    grouped_events = []
    active_flights = {}

    for log in raw_logs:
        crew_name = log.mission.contact_person if log.mission else "Невідомо"
        if crew_name == "Невідомо" and log.details:
            import re
            match = re.search(r"екіпажу\s+([^\s（(]+)", log.details)
            if match:
                crew_name = match.group(1)

        status_raw = log.new_status.lower() if log.new_status else ""
        details_raw = (log.details or "").lower()
        
        is_landing = (
            "бг 1" in status_raw or 
            "очікування" in status_raw or 
            "завершено" in status_raw or 
            "посадка" in details_raw or 
            "втрата" in details_raw or
            "земля" in details_raw
        )

        if is_landing and crew_name in active_flights:
            flight_data = active_flights.pop(crew_name)
            flight_data['end_time'] = log.timestamp
            if "втрата" in details_raw or "втрата" in status_raw:
                flight_data['event'] = "❌ ВТРАТА БОРТА"
                flight_data['details'] = log.details
            else:
                flight_data['details'] = f"Посадка/Завершення. {log.details or ''}"
            grouped_events.append(flight_data)
            
        elif "бойовий" in status_raw or "нтп" in status_raw or "тренувальн" in status_raw or "цілі" in status_raw:
            if crew_name in active_flights:
                old_flight = active_flights.pop(crew_name)
                old_flight['end_time'] = log.timestamp
                old_flight['details'] += " (Автоматично закрито новим злітом)"
                grouped_events.append(old_flight)
                
            event_type = "🚀 БОЙОВИЙ ВИЛІТ" if ("бойовий" in status_raw or "цілі" in status_raw) else "⚡ НАВЧАЛЬНИЙ (НТП)"
            active_flights[crew_name] = {
                'crew': crew_name,
                'event': event_type,
                'start_time': log.timestamp,
                'end_time': None,
                'details': log.details or "Виліт зафіксовано"
            }
        else:
            if "не бг" in status_raw or "аварій" in status_raw:
                event_name = "⚠️ АВАРІЙНИЙ СТАН (НЕ БГ)"
            elif "створено" in status_raw or "зареєстрував" in details_raw:
                event_name = "📝 СТВОРЕННЯ ЗАЯВКИ"
            else:
                event_name = "⚙️ СИСТЕМНА ПОДІЯ / ЗМІНА БД"
                
            grouped_events.append({
                'crew': crew_name,
                'event': event_name,
                'start_time': log.timestamp,
                'end_time': log.timestamp,
                'details': log.details or "Параметри оновлено"
            })

    for crew_name, flight_data in active_flights.items():
        grouped_events.append(flight_data)

    grouped_events.reverse()

    context = {
        'events': grouped_events[:100],
    }
    return render(request, 'manager_logs.html', context)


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
                details="Екіпаж вніс зміни в параметри добової заявки"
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
        
        # Кінець функції client_dashboard має виглядати ТАК (без рефрешу):
    return render(request, 'client_dashboard.html', {'mission': mission})
@login_required(login_url='login')
def change_status(request, mission_id, action):
    mission = get_object_or_404(MissionRequest, id=mission_id)
    if not request.user.is_staff and mission.crew != request.user:
        return redirect('index')
        
    old_status_display = mission.get_status_display()
    details_text = ""
    
    # ХАК ДЛЯ ЧАСУ: При будь-якій зміні статусу (крім завершення зміни) фіксуємо точний час початку нового стану
    if action != 'finish':
        mission.actual_start_time = timezone.now()
    
    if action == 'start_duty': 
        mission.status = 'bg1'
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
    elif action == 'detonation_success':
        mission.status = 'bg1'
        mission.target_number = None
        mission.position_list = None
        details_text = "ПІДРИВ ПО ЦІЛІ. Успішне виконання місії. Повернення в БГ 1."    
    elif action == 'land_lost': 
        mission.status = 'bg1'
        mission.target_number = None
        mission.position_list = None
        details_text = "Фиксація події: ВТРАТА БОРТА. Повернення в БГ 1."
        
    elif action == 'finish': 
        mission.status = 'completed'
        details_text = "Чергування завершено, зміну закрито"
        
        # ... [весь ваш поточний код логіки change_status залишається вище] ...
    mission.save()
    
    StatusLog.objects.create(
        mission=mission,
        operator=request.user,
        old_status=old_status_display,
        new_status=mission.get_status_display(),
        details=details_text
    )
    
    # БЕЗПЕЧНИЙ РЕДІРЕКТ: Повністю очищає пам'ять браузера від повторного відправлення форм
    from django.http import HttpResponseRedirect
    from django.urls import reverse

    if request.user.is_staff:
        return HttpResponseRedirect(reverse('manager_dashboard'))
    
    return HttpResponseRedirect(reverse('client_dashboard'))

