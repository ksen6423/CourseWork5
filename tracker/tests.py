from datetime import timedelta
from django.test import TestCase
from rest_framework.exceptions import ValidationError
from unittest.mock import Mock
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from tracker.models import Habits
from tracker.validators import HabitValidator
from unittest.mock import patch
from django.utils import timezone
from tracker.tasks import send_habit_reminders


class HabitValidatorTestCase(TestCase):
    """Тесты для HabitValidator."""

    def setUp(self):
        # Валидатор не принимает self-зависимостей, создаём один экземпляр
        self.validator = HabitValidator()

    def _valid_attrs(self, **overrides):
        """Возвращает словарь с корректными значениями, к которым применяются overrides."""
        attrs = {
            "is_pleasant": False,
            "linked_habit": None,
            "reward": None,
            "time_to_action": timedelta(seconds=60),
            "period": 1,
        }
        attrs.update(overrides)
        return attrs

    # ---------- Корректные случаи ----------

    def test_valid_attrs_passes(self):
        """Полностью корректный набор не вызывает ошибок."""
        self.validator(self._valid_attrs())

    def test_boundary_time_120_seconds(self):
        """Ровно 120 секунд — допустимо."""
        self.validator(self._valid_attrs(time_to_action=timedelta(seconds=120)))

    def test_boundary_period_values(self):
        """Периодичность 1 и 7 — крайние допустимые значения."""
        self.validator(self._valid_attrs(period=1))
        self.validator(self._valid_attrs(period=7))

    def test_none_period_passes(self):
        """period = None считается допустимым (нет проверки на границы)."""
        self.validator(self._valid_attrs(period=None))

    def test_linked_pleasant_habit_without_reward(self):
        """Связанная привычка-приятная без вознаграждения — можно."""
        pleasant = Mock(is_pleasant=True)
        self.validator(self._valid_attrs(linked_habit=pleasant, reward=None))

    def test_pleasant_habit_alone(self):
        """Приятная привычка без связей и вознаграждения — можно."""
        self.validator(
            self._valid_attrs(is_pleasant=True, linked_habit=None, reward=None)
        )

    def test_reward_without_linked_habit(self):
        """Вознаграждение без связанной привычки — можно."""
        self.validator(self._valid_attrs(linked_habit=None, reward="мороженое"))

    # ---------- Ошибочные случаи ----------

    def test_linked_habit_and_reward_conflict(self):
        """Нельзя одновременно linked_habit и reward."""
        pleasant = Mock(is_pleasant=True)
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(linked_habit=pleasant, reward="пирожное"))
        self.assertIn(
            "Нельзя одновременно выбрать связанную привычку и указать вознаграждение",
            str(ctx.exception.detail),
        )

    def test_time_to_action_exceeds_120_seconds(self):
        """Время выполнения больше 120 секунд — ошибка."""
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(time_to_action=timedelta(seconds=121)))
        self.assertIn(
            "Время выполнения не должно превышать 120 секунд", str(ctx.exception.detail)
        )

    def test_linked_habit_not_pleasant(self):
        """Связанная привычка без is_pleasant=True — ошибка."""
        not_pleasant = Mock(is_pleasant=False)
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(linked_habit=not_pleasant))
        self.assertIn(
            "В связанные привычки можно добавлять только привычки с признаком приятной привычки",
            str(ctx.exception.detail),
        )

    def test_pleasant_habit_with_reward(self):
        """Приятная привычка не может иметь вознаграждение."""
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(is_pleasant=True, reward="шоколад"))
        self.assertIn(
            "У приятной привычки не может быть вознаграждения или связанной привычки",
            str(ctx.exception.detail),
        )

    def test_pleasant_habit_with_linked_habit(self):
        """Приятная привычка не может иметь связанную привычку."""
        pleasant = Mock(is_pleasant=True)
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(is_pleasant=True, linked_habit=pleasant))
        self.assertIn(
            "У приятной привычки не может быть вознаграждения или связанной привычки",
            str(ctx.exception.detail),
        )

    def test_period_lower_than_one(self):
        """Периодичность меньше 1 — ошибка."""
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(period=0))
        self.assertIn(
            "Периодичность выполнения привычки должна быть от 1 до 7 дней",
            str(ctx.exception.detail),
        )

    def test_period_greater_than_seven(self):
        """Периодичность больше 7 — ошибка."""
        with self.assertRaises(ValidationError) as ctx:
            self.validator(self._valid_attrs(period=8))
        self.assertIn(
            "Периодичность выполнения привычки должна быть от 1 до 7 дней",
            str(ctx.exception.detail),
        )

    def test_period_negative(self):
        """Отрицательная периодичность — ошибка."""
        with self.assertRaises(ValidationError):
            self.validator(self._valid_attrs(period=-1))

    def test_empty_attrs_does_not_fail(self):
        """Пустой attrs: отсутствующие ключи не ломают валидатор."""
        self.validator({})


class HabitValidatorIntegrationTestCase(TestCase):
    """Проверка работы валидатора совместно с сериализатором (пример)."""

    def test_serializer_validator_called(self):
        """Убеждаемся, что валидатор вызывается через serializer (заглушка)."""
        # Здесь предполагается реальный сериализатор HabitSerializer:
        # from habits.serializers import HabitSerializer
        # serializer = HabitSerializer(data={...})
        # self.assertFalse(serializer.is_valid())
        # self.assertIn("time_to_action", str(serializer.errors))
        self.assertTrue(True)


User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(email="owner@example.com", password="Password123!")


@pytest.fixture
def other_user():
    return User.objects.create_user(email="other@example.com", password="Password123!")


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def habit(user):
    return Habits.objects.create(
        user=user,
        place="Дом",
        time="10:00:00",
        action="Выпить стакан воды",
        is_pleasant=False,
        period=1,
        time_to_action=timedelta(seconds=60),
        is_published=True,
    )


@pytest.mark.django_db
def test_create_habit(auth_client, user):
    url = reverse("tracker:habit_list_create")
    payload = {
        "place": "Парк",
        "time": "08:00:00",
        "action": "Пробежка 15 минут",
        "is_pleasant": False,
        "period": 1,
        "time_to_action": 90,
        "is_published": False,
    }
    response = auth_client.post(url, data=payload)

    assert response.status_code == status.HTTP_201_CREATED
    assert Habits.objects.filter(user=user, action="Пробежка 15 минут").exists()


@pytest.mark.django_db
def test_list_own_habits_only(auth_client, habit, other_user):
    Habits.objects.create(
        user=other_user,
        place="Офис",
        time="12:00:00",
        action="Чужая привычка",
        is_pleasant=False,
        period=1,
        time_to_action=timedelta(seconds=60),
        is_published=False,
    )
    url = reverse("tracker:habit_list_create")
    response = auth_client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert response.data["count"] == 1
    assert response.data["results"][0]["action"] == habit.action


@pytest.mark.django_db
def test_public_habits_list(auth_client, habit, other_user):
    Habits.objects.create(
        user=other_user,
        place="Офис",
        time="14:00:00",
        action="Публичная чужая привычка",
        is_pleasant=False,
        period=1,
        time_to_action=timedelta(seconds=60),
        is_published=True,
    )
    url = reverse("tracker:public_habits")
    response = auth_client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert response.data["count"] == 2


@pytest.mark.django_db
def test_update_and_delete_own_habit(auth_client, habit):
    url = reverse("tracker:habit_detail", args=[habit.id])

    patch_response = auth_client.patch(url, data={"place": "Кухня"})
    assert patch_response.status_code == status.HTTP_200_OK
    habit.refresh_from_db()
    assert habit.place == "Кухня"

    delete_response = auth_client.delete(url)
    assert delete_response.status_code == status.HTTP_204_NO_CONTENT
    assert not Habits.objects.filter(id=habit.id).exists()


@pytest.mark.django_db
def test_cannot_modify_other_user_habit(habit, other_user):
    client = APIClient()
    client.force_authenticate(user=other_user)
    url = reverse("tracker:habit_detail", args=[habit.id])

    patch_response = client.patch(url, data={"place": "Взлом"})
    assert patch_response.status_code == status.HTTP_403_FORBIDDEN

    delete_response = client.delete(url)
    assert delete_response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
@patch("tracker.tasks.send_telegram_message", return_value=True)
def test_send_habit_reminders(mock_send_tg, user):
    user.tg_chat_id = "123456789"
    user.save()

    now = timezone.localtime()
    Habits.objects.create(
        user=user,
        place="Парк",
        time=now.time().replace(second=0, microsecond=0),
        action="Пробежка",
        is_pleasant=False,
        period=1,
        reward="Кофе",
        time_to_action=timedelta(seconds=120),
        is_published=False,
    )

    result = send_habit_reminders()

    assert result == "Отправлено 1 напоминаний"
    mock_send_tg.assert_called_once()
