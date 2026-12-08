import json
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST
from .models import ActionLog, Pet
from .services import (
    SPECIES_META,
    ensure_default_pet,
    perform_action,
    serialize_pet,
    sync_pet_time,
)


def _extract_payload(request) -> dict:
    """Зчитує дані запиту з JSON-тіла або form-data."""
    if request.content_type and 'application/json' in request.content_type:
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


def index(request):
    """Відображає головну інтерактивну сторінку симулятора."""
    ensure_default_pet()
    pets = list(Pet.objects.all())
    pet_id = request.GET.get('pet')
    active_pet = None
    if pet_id and pet_id.isdigit():
        active_pet = Pet.objects.filter(pk=int(pet_id)).first()
    if active_pet is None:
        active_pet = pets[0]

    sync_pet_time(active_pet)
    pet_data = serialize_pet(active_pet)
    return render(
        request,
        'simulator/index.html',
        {
            'pet': active_pet,
            'pet_data': pet_data,
            'pets': pets,
            'species_choices': Pet.SPECIES_CHOICES,
            'species_meta': SPECIES_META,
        },
    )


def stats(request):
    """Відображає статистику догляду та журнал подій."""
    ensure_default_pet()
    pets_stats = Pet.objects.annotate(actions_count=Count('logs')).order_by('-level', '-xp', '-actions_count')
    recent_logs = ActionLog.objects.select_related('pet').all()[:25]
    action_breakdown = (
        ActionLog.objects.values('action')
        .annotate(total=Count('id'))
        .order_by('-total')
    )
    action_labels = dict(ActionLog.ACTION_CHOICES)
    breakdown_rows = [
        {'action': row['action'], 'label': action_labels.get(row['action'], row['action']), 'total': row['total']}
        for row in action_breakdown
    ]
    return render(
        request,
        'simulator/stats.html',
        {
            'pets_stats': pets_stats,
            'recent_logs': recent_logs,
            'breakdown_rows': breakdown_rows,
            'total_actions': ActionLog.objects.count(),
        },
    )


@require_GET
def pet_state(request, pet_id: int):
    """Повертає актуальний стан улюбленця у форматі JSON."""
    pet = get_object_or_404(Pet, pk=pet_id)
    sync_pet_time(pet)
    return JsonResponse({'ok': True, 'pet': serialize_pet(pet)})


@require_POST
def pet_action(request, pet_id: int):
    """Виконує інтерактивну дію (годування, гра, лікування, сон, купання тощо)."""
    pet = get_object_or_404(Pet, pk=pet_id)
    payload = _extract_payload(request)
    action_name = (payload.get('action') or '').strip()
    if not action_name:
        return JsonResponse({'ok': False, 'message': 'Не вказано дію.'}, status=400)

    ok, message, pet_data = perform_action(pet, action_name)
    status_code = 200 if ok or message != 'Невідома дія.' else 400
    return JsonResponse({'ok': ok, 'message': message, 'pet': pet_data}, status=status_code)


@require_POST
def create_pet(request):
    """Створює нового віртуального улюбленця."""
    payload = _extract_payload(request)
    name = (payload.get('name') or '').strip()
    species = (payload.get('species') or 'cat').strip()

    if not name:
        return JsonResponse({'ok': False, 'message': 'Введіть імʼя улюбленця.'}, status=400)
    if len(name) > 50:
        return JsonResponse({'ok': False, 'message': 'Імʼя не може перевищувати 50 символів.'}, status=400)
    if species not in dict(Pet.SPECIES_CHOICES):
        return JsonResponse({'ok': False, 'message': 'Обрано некоректний вид улюбленця.'}, status=400)

    pet = Pet.objects.create(name=name, species=species)
    ActionLog.objects.create(
        pet=pet,
        action='adopt',
        message=f'{pet.get_species_display()} {pet.name} приєднався до твоєї родини!',
    )
    return JsonResponse({'ok': True, 'message': f'Улюбленець {pet.name} створений!', 'pet': serialize_pet(pet)}, status=201)
