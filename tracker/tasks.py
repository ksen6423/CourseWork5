from celery import shared_task
from django.utils import timezone
from .models import Habits
from .services import send_telegram_message


@shared_task
def send_habit_reminders():
    """Каждую минуту проверяем привычки, время которых совпало с текущим."""
    now = timezone.localtime()
    current_time = now.time().replace(second=0, microsecond=0)

    habits = Habits.objects.filter(
        time__hour=current_time.hour,
        time__minute=current_time.minute,
        user__tg_chat_id__isnull=False,
    ).select_related("user")

    sent = 0
    for habit in habits:
        text = (
            f"Напоминание: пора выполнить привычку!\n"
            f"Место: {habit.place}\n"
            f"Действие: {habit.action}\n"
            f"Время на выполнение: {habit.time_to_action}\n"
        )
        if habit.reward:
            text += f"Вознаграждение: {habit.reward}\n"
        elif habit.linked_habit:
            text += f"Приятная привычка: {habit.linked_habit.action}\n"

        if send_telegram_message(habit.user.tg_chat_id, text):
            sent += 1

    return f"Отправлено {sent} напоминаний"
