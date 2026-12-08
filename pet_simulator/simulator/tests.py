import json
from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import ActionLog, Pet
from .services import compute_mood, perform_action, sync_pet_time


class PetSimulatorTests(TestCase):
    def setUp(self):
        self.pet = Pet.objects.create(
            name='Барсік',
            species='cat',
            hunger=60,
            happiness=60,
            health=70,
            energy=60,
            cleanliness=60,
        )

    def test_index_renders_and_creates_default_pet_when_empty(self):
        Pet.objects.all().delete()
        response = self.client.get(reverse('simulator:index'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Pet.objects.count(), 1)
        self.assertContains(response, 'Мурчик')

    def test_stats_page_renders(self):
        ActionLog.objects.create(pet=self.pet, action='feed', message='Погодовано')
        response = self.client.get(reverse('simulator:stats'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Барсік')
        self.assertContains(response, 'Погодовано')

    def test_feed_play_heal_clean_cuddle_clamp_and_log(self):
        ok, _, data = perform_action(self.pet, 'feed')
        self.assertTrue(ok)
        self.assertEqual(data['hunger'], 85)

        ok, _, data = perform_action(self.pet, 'feed')
        self.assertTrue(ok)
        self.assertEqual(data['hunger'], 100)

        ok, _, data = perform_action(self.pet, 'play')
        self.assertTrue(ok)
        self.assertGreater(data['happiness'], 60)
        self.assertLess(data['energy'], 60)

        ok, _, data = perform_action(self.pet, 'heal')
        self.assertTrue(ok)
        self.assertGreater(data['health'], 70)

        ok, _, data = perform_action(self.pet, 'clean')
        self.assertTrue(ok)
        self.assertGreater(data['cleanliness'], 60)

        ok, _, data = perform_action(self.pet, 'cuddle')
        self.assertTrue(ok)
        self.assertGreaterEqual(ActionLog.objects.filter(pet=self.pet).count(), 6)

    def test_play_rejected_when_energy_too_low(self):
        self.pet.energy = 10
        self.pet.save()
        ok, msg, _ = perform_action(self.pet, 'play')
        self.assertFalse(ok)
        self.assertIn('втомився', msg)

    def test_sleep_blocks_other_actions_until_woken(self):
        ok, _, data = perform_action(self.pet, 'sleep')
        self.assertTrue(ok)
        self.assertTrue(data['is_sleeping'])

        ok_feed, msg, _ = perform_action(self.pet, 'feed')
        self.assertFalse(ok_feed)
        self.assertIn('спить', msg)

        ok_wake, _, data = perform_action(self.pet, 'sleep')
        self.assertTrue(ok_wake)
        self.assertFalse(data['is_sleeping'])

    def test_critical_state_requires_revive(self):
        self.pet.health = 0
        self.pet.save()
        mood_key, _, _ = compute_mood(self.pet)
        self.assertEqual(mood_key, 'critical')

        ok, _, _ = perform_action(self.pet, 'feed')
        self.assertFalse(ok)

        ok_revive, _, data = perform_action(self.pet, 'revive')
        self.assertTrue(ok_revive)
        self.assertEqual(data['health'], 80)

    def test_level_up_on_xp_threshold(self):
        self.pet.xp = 95
        self.pet.save()
        ok, msg, data = perform_action(self.pet, 'feed')
        self.assertTrue(ok)
        self.assertEqual(data['level'], 2)
        self.assertIn('Новий рівень', msg)

    def test_sync_pet_time_decays_stats(self):
        self.pet.last_updated = timezone.now() - timedelta(minutes=3)
        self.pet.save()
        changed = sync_pet_time(self.pet)
        self.assertTrue(changed)
        self.pet.refresh_from_db()
        self.assertLess(self.pet.hunger, 60)

    def test_api_pet_action_and_create_pet(self):
        action_url = reverse('simulator:pet_action', args=[self.pet.id])
        res = self.client.post(
            action_url,
            data=json.dumps({'action': 'feed'}),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['pet']['hunger'], 85)

        bad_res = self.client.post(
            action_url,
            data=json.dumps({'action': 'unknown'}),
            content_type='application/json',
        )
        self.assertEqual(bad_res.status_code, 400)

        create_url = reverse('simulator:create_pet')
        create_res = self.client.post(
            create_url,
            data=json.dumps({'name': 'Спарк', 'species': 'dragon'}),
            content_type='application/json',
        )
        self.assertEqual(create_res.status_code, 201)
        self.assertEqual(Pet.objects.filter(name='Спарк', species='dragon').count(), 1)

        invalid_create = self.client.post(
            create_url,
            data=json.dumps({'name': '', 'species': 'cat'}),
            content_type='application/json',
        )
        self.assertEqual(invalid_create.status_code, 400)
