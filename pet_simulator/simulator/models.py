from django.db import models
from django.utils import timezone


class Pet(models.Model):
    """Модель віртуального домашнього улюбленця."""

    SPECIES_CHOICES = [
        ('cat', 'Котик'),
        ('dog', 'Песик'),
        ('fox', 'Лисичка'),
        ('dragon', 'Дракончик'),
    ]

    name = models.CharField('Імʼя', max_length=50)
    species = models.CharField('Вид', max_length=20, choices=SPECIES_CHOICES, default='cat')
    hunger = models.PositiveSmallIntegerField('Ситість', default=75)
    happiness = models.PositiveSmallIntegerField('Щастя', default=80)
    health = models.PositiveSmallIntegerField('Здоровʼя', default=90)
    energy = models.PositiveSmallIntegerField('Енергія', default=85)
    cleanliness = models.PositiveSmallIntegerField('Чистота', default=85)
    xp = models.PositiveIntegerField('Досвід', default=0)
    level = models.PositiveSmallIntegerField('Рівень', default=1)
    is_sleeping = models.BooleanField('Спить', default=False)
    created_at = models.DateTimeField('Створено', auto_now_add=True)
    last_updated = models.DateTimeField('Останнє оновлення', default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Улюбленець'
        verbose_name_plural = 'Улюбленці'

    def __str__(self):
        return f"{self.name} ({self.get_species_display()}, рів. {self.level})"


class ActionLog(models.Model):
    """Журнал дій та подій догляду за улюбленцем."""

    ACTION_CHOICES = [
        ('adopt', 'Знайомство'),
        ('feed', 'Годування'),
        ('treat', 'Смаколик'),
        ('play', 'Гра'),
        ('heal', 'Лікування'),
        ('clean', 'Купання'),
        ('sleep', 'Сон'),
        ('wake', 'Пробудження'),
        ('cuddle', 'Погладжування'),
        ('time_skip', 'Плин часу'),
        ('revive', 'Відновлення'),
    ]

    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name='logs', verbose_name='Улюбленець')
    action = models.CharField('Дія', max_length=20, choices=ACTION_CHOICES)
    message = models.CharField('Опис події', max_length=255)
    created_at = models.DateTimeField('Час', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Запис журналу'
        verbose_name_plural = 'Журнал подій'

    def __str__(self):
        return f"[{self.pet.name}] {self.get_action_display()}: {self.message}"
