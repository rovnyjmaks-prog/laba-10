import random
from datetime import timedelta
from django.utils import timezone
from .models import ActionLog, Pet

STAT_FIELDS = ('hunger', 'happiness', 'health', 'energy', 'cleanliness')

SPECIES_META = {
    'cat': {'emoji': '🐱', 'title': 'Котик', 'sound': 'Мяу!'},
    'dog': {'emoji': '🐶', 'title': 'Песик', 'sound': 'Гав!'},
    'fox': {'emoji': '🦊', 'title': 'Лисичка', 'sound': 'Фир-фир!'},
    'dragon': {'emoji': '🐲', 'title': 'Дракончик', 'sound': 'Р-р-р!'},
}

ACTION_SPECS = {
    'feed': {
        'deltas': {'hunger': 25, 'happiness': 5, 'cleanliness': -5},
        'xp': 12,
        'log_action': 'feed',
        'messages': [
            'Смачний обід! Мисочка аж блищить.',
            'Апетит чудовий! Ситість помітно зросла.',
            'Хрум-хрум! Дякую за смачну їжу!',
        ],
    },
    'treat': {
        'deltas': {'hunger': 12, 'happiness': 18, 'health': -2, 'cleanliness': -3},
        'xp': 10,
        'log_action': 'treat',
        'messages': [
            'Улюблений смаколик підняв настрій до небес!',
            'Оце так десерт! Хвостик крутиться від радості.',
            'Смакота! Але не забувай про звичайний корм.',
        ],
    },
    'play': {
        'deltas': {'happiness': 24, 'energy': -18, 'hunger': -10, 'cleanliness': -10},
        'xp': 18,
        'min_energy': 15,
        'messages': [
            'Веселі ігри з мʼячиком! Емоції через край!',
            'Пострибали й побігали на славу!',
            'Найкраща гра за весь день!',
        ],
    },
    'heal': {
        'deltas': {'health': 32, 'happiness': -6, 'energy': 5},
        'xp': 15,
        'messages': [
            'Вітаміни й турбота зробили свою справу — здоровʼя міцнішає!',
            'Гіркі ліки, зате самопочуття одразу краще.',
            'Огляд та лікування пройшли успішно!',
        ],
    },
    'clean': {
        'deltas': {'cleanliness': 35, 'happiness': 8, 'energy': -5},
        'xp': 12,
        'messages': [
            'Тепла ванна з бульбашками! Шерстка блищить чистотою.',
            'Свіжість і порядок! Тепер так приємно обійматися.',
            'Купання завершено — жодної пилинки!',
        ],
    },
    'cuddle': {
        'deltas': {'happiness': 12},
        'xp': 6,
        'messages': [
            'Мур-мур, як приємно, коли мене гладять!',
            'Обійми лікують будь-яку нудьгу!',
            'Сердечко наповнюється теплом і радістю!',
        ],
    },
}

MOOD_SPEECHES = {
    'critical': ('Критичний стан', 'Мені дуже погано... Натисни «Відновити», щоб я одужав!'),
    'sleeping': ('Спить', 'Хр-р-р... Відновлюю сили у солодких снах...'),
    'sick': ('Прихворів', 'Апчхи! Мені потрібне лікування та твоя турбота.'),
    'hungry': ('Голодний', 'У животику вже бурчить... Погодуй мене, будь ласка!'),
    'dirty': ('Забруднився', 'Мені б не завадило прийняти теплу ванну!'),
    'tired': ('Втомлений', 'Очі самі заплющуються... Час подрімати.'),
    'sad': ('Сумує', 'Мені трохи самотньо. Пограймося або погладь мене!'),
    'happy': ('Щасливий', 'Я почуваюся чудово! Ти — найкращий господар!'),
    'content': ('Спокійний', 'Усе гаразд! Чим займемося далі?'),
}


def clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, int(value)))


def xp_for_next_level(level: int) -> int:
    return level * 100


def compute_mood(pet: Pet) -> tuple[str, str, str]:
    """Визначає поточний емоційний та фізичний стан улюбленця."""
    if pet.health == 0:
        key = 'critical'
    elif pet.is_sleeping:
        key = 'sleeping'
    elif pet.health < 35:
        key = 'sick'
    elif pet.hunger < 30:
        key = 'hungry'
    elif pet.cleanliness < 30:
        key = 'dirty'
    elif pet.energy < 25:
        key = 'tired'
    elif pet.happiness < 35:
        key = 'sad'
    elif pet.happiness >= 80 and pet.hunger >= 70 and pet.health >= 80:
        key = 'happy'
    else:
        key = 'content'

    label, speech = MOOD_SPEECHES[key]
    return key, label, speech


def _grant_xp(pet: Pet, amount: int) -> bool:
    """Додає досвід і підвищує рівень за потреби. Повертає True при підвищенні рівня."""
    leveled_up = False
    pet.xp += amount
    while pet.xp >= xp_for_next_level(pet.level):
        pet.xp -= xp_for_next_level(pet.level)
        pet.level += 1
        leveled_up = True
    return leveled_up


def _apply_single_tick(pet: Pet) -> None:
    """Застосовує один крок плину часу до показників улюбленця."""
    if pet.health == 0:
        return

    if pet.is_sleeping:
        pet.energy = clamp(pet.energy + 8)
        pet.hunger = clamp(pet.hunger - 2)
        pet.health = clamp(pet.health + 2)
        if pet.energy >= 100:
            pet.is_sleeping = False
    else:
        pet.hunger = clamp(pet.hunger - 3)
        pet.happiness = clamp(pet.happiness - 2)
        pet.energy = clamp(pet.energy - 2)
        pet.cleanliness = clamp(pet.cleanliness - 2)

    if pet.hunger < 20 or pet.cleanliness < 20:
        pet.health = clamp(pet.health - 3)
    if pet.energy == 0 and not pet.is_sleeping:
        pet.is_sleeping = True


def sync_pet_time(pet: Pet, now=None) -> bool:
    """Синхронізує стан улюбленця відповідно до реального часу, що минув."""
    now = now or timezone.now()
    elapsed_seconds = (now - pet.last_updated).total_seconds()
    ticks = int(elapsed_seconds // 30)
    if ticks <= 0:
        return False

    capped_ticks = min(ticks, 20)
    for _ in range(capped_ticks):
        _apply_single_tick(pet)

    pet.last_updated = pet.last_updated + timedelta(seconds=ticks * 30)
    pet.save()
    return True


def serialize_pet(pet: Pet) -> dict:
    """Формує JSON-подання улюбленця разом із настроєм та останніми подіями."""
    mood_key, mood_label, speech = compute_mood(pet)
    species_info = SPECIES_META.get(pet.species, SPECIES_META['cat'])
    logs = [
        {
            'id': log.id,
            'action': log.action,
            'action_label': log.get_action_display(),
            'message': log.message,
            'created_at': timezone.localtime(log.created_at).strftime('%H:%M:%S'),
        }
        for log in pet.logs.all()[:8]
    ]
    next_xp = xp_for_next_level(pet.level)
    return {
        'id': pet.id,
        'name': pet.name,
        'species': pet.species,
        'species_label': species_info['title'],
        'species_emoji': species_info['emoji'],
        'species_sound': species_info['sound'],
        'hunger': pet.hunger,
        'happiness': pet.happiness,
        'health': pet.health,
        'energy': pet.energy,
        'cleanliness': pet.cleanliness,
        'xp': pet.xp,
        'next_level_xp': next_xp,
        'xp_percent': int((pet.xp / next_xp) * 100) if next_xp else 0,
        'level': pet.level,
        'is_sleeping': pet.is_sleeping,
        'mood': mood_key,
        'mood_label': mood_label,
        'speech': speech,
        'logs': logs,
    }


def ensure_default_pet() -> Pet:
    """Повертає існуючого улюбленця або створює стартового котика."""
    pet = Pet.objects.first()
    if pet is None:
        pet = Pet.objects.create(name='Мурчик', species='cat')
        ActionLog.objects.create(
            pet=pet,
            action='adopt',
            message='Вітаємо! Котик Мурчик оселився у твоєму домі.',
        )
    return pet


def perform_action(pet: Pet, action_name: str) -> tuple[bool, str, dict]:
    """Виконує ігрову дію над улюбленцем та зберігає результат у БД."""
    sync_pet_time(pet)

    if action_name == 'revive':
        pet.hunger = 70
        pet.happiness = 70
        pet.health = 80
        pet.energy = 75
        pet.cleanliness = 80
        pet.is_sleeping = False
        pet.last_updated = timezone.now()
        pet.save()
        msg = f'{pet.name} повністю відновив сили та готовий до нових пригод!'
        ActionLog.objects.create(pet=pet, action='revive', message=msg)
        return True, msg, serialize_pet(pet)

    if pet.health == 0:
        msg = f'{pet.name} у критичному стані! Натисни «Відновити», щоб допомогти.'
        return False, msg, serialize_pet(pet)

    if action_name == 'sleep':
        pet.is_sleeping = not pet.is_sleeping
        if pet.is_sleeping:
            log_action = 'sleep'
            msg = f'{pet.name} вмостився спати та набирається сил.'
        else:
            log_action = 'wake'
            msg = f'{pet.name} солодко потягнувся і прокинувся!'
        pet.last_updated = timezone.now()
        pet.save()
        ActionLog.objects.create(pet=pet, action=log_action, message=msg)
        return True, msg, serialize_pet(pet)

    if action_name == 'time_skip':
        for _ in range(5):
            _apply_single_tick(pet)
        pet.last_updated = timezone.now()
        pet.save()
        msg = 'Минула одна ігрова година — показники змінилися.'
        ActionLog.objects.create(pet=pet, action='time_skip', message=msg)
        return True, msg, serialize_pet(pet)

    if pet.is_sleeping:
        msg = f'{pet.name} зараз спить! Спочатку розбуди його.'
        return False, msg, serialize_pet(pet)

    spec = ACTION_SPECS.get(action_name)
    if spec is None:
        return False, 'Невідома дія.', serialize_pet(pet)

    min_energy = spec.get('min_energy', 0)
    if pet.energy < min_energy:
        msg = f'{pet.name} занадто втомився для гри! Дай йому трохи поспати.'
        return False, msg, serialize_pet(pet)

    for field, delta in spec['deltas'].items():
        setattr(pet, field, clamp(getattr(pet, field) + delta))

    leveled_up = _grant_xp(pet, spec['xp'])
    pet.last_updated = timezone.now()
    pet.save()

    msg = random.choice(spec['messages'])
    if leveled_up:
        msg = f'{msg} Новий рівень: {pet.level}!'

    log_action = spec.get('log_action', action_name)
    ActionLog.objects.create(pet=pet, action=log_action, message=msg)
    return True, msg, serialize_pet(pet)
