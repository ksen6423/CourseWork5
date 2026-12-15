from datetime import timedelta
from rest_framework.serializers import ValidationError


class HabitValidator:
    def __call__(self, attrs):
        is_pleasant = attrs.get("is_pleasant")
        linked_habit = attrs.get("linked_habit")
        reward = attrs.get("reward")
        time_to_action = attrs.get("time_to_action")
        period = attrs.get("period")

        if linked_habit and reward:
            raise ValidationError(
                "Нельзя одновременно выбрать связанную привычку и указать вознаграждение."
            )

        if time_to_action and time_to_action > timedelta(seconds=120):
            raise ValidationError("Время выполнения не должно превышать 120 секунд.")

        if linked_habit and not linked_habit.is_pleasant:
            raise ValidationError(
                "В связанные привычки можно добавлять только привычки с признаком приятной привычки."
            )

        if is_pleasant and (reward or linked_habit):
            raise ValidationError(
                "У приятной привычки не может быть вознаграждения или связанной привычки."
            )

        if period is not None and (period < 1 or period > 7):
            raise ValidationError(
                "Периодичность выполнения привычки должна быть от 1 до 7 дней."
            )
