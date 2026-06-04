from django.db import models
from django.contrib.auth.models import User

# 1. ЦЕЙ КЛАС МАЄ ЙТИ ПЕРШИМ
class MissionRequest(models.Model):
    STATUS_CHOICES = [
        ('inactive', 'Не активний'),
        ('bg1', 'БГ 1 (Очікування)'),
        ('ntp_flight', 'НТП (Тренувальний виліт)'),
        ('combat_flight', 'Небо по цілі (Бойовий виліт)'),
        ('not_ready', 'Не БГ'),
        ('completed', 'Чергування завершено'),
    ]

    crew = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Екіпаж")
    department = models.CharField(max_length=100, verbose_name="Підрозділ")
    
    bkp = models.CharField(max_length=100, blank=True, null=True, verbose_name="БКП")
    uav_board = models.CharField(max_length=100, blank=True, null=True, verbose_name="Борт")
    
    location = models.CharField(max_length=250, verbose_name="Район (+)")
    working_radius = models.IntegerField(verbose_name="Радіус (км)")
    working_height = models.IntegerField(verbose_name="Висота (м)")
    contact_person = models.CharField(max_length=200, verbose_name="Контакт")
    
    video_frequency = models.CharField(max_length=100, blank=True, null=True, verbose_name="Відео")
    control_frequency = models.CharField(max_length=100, blank=True, null=True, verbose_name="Керування")
    
    target_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="По цілі")
    position_list = models.CharField(max_length=100, blank=True, null=True, verbose_name="Позиція (список)")
    
    not_ready_reason = models.TextField(blank=True, null=True, verbose_name="Причини")
    recovery_time = models.CharField(max_length=100, blank=True, null=True, verbose_name="Орієнтовний час відновлення")
    
    start_time = models.DateTimeField(blank=True, null=True, verbose_name="Дата та час початку")
    end_time = models.DateTimeField(blank=True, null=True, verbose_name="Дата та час завершення")
    actual_start_time = models.DateTimeField(blank=True, null=True, verbose_name="Фактичний старт")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive', verbose_name="Статус")

    def __str__(self):
        return f"{self.contact_person} — {self.get_status_display()}"


# 2. ЦЕЙ КЛАС МАЄ ЙТИ ДРУГИМ (бо він посилається на перший)
class StatusLog(models.Model):
    mission = models.ForeignKey(MissionRequest, on_delete=models.CASCADE, related_name='logs', verbose_name="Заявка")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Час події")
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Хто змінив")
    old_status = models.CharField(max_length=50, verbose_name="Старий статус")
    new_status = models.CharField(max_length=50, verbose_name="Новий статус")
    details = models.TextField(blank=True, null=True, verbose_name="Додаткові дані")

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.timestamp.strftime('%H:%M:%S')}] {self.new_status}"
