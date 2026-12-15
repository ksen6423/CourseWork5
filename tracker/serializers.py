from rest_framework import serializers
from tracker.models import Habits
from tracker.validators import HabitValidator


class HabitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habits
        fields = "__all__"
        read_only_fields = ("user",)

    def validate(self, attrs):
        instance_data = {}
        if self.instance:
            instance_data = {
                "is_pleasant": self.instance.is_pleasant,
                "linked_habit": self.instance.linked_habit,
                "reward": self.instance.reward,
                "time_to_action": self.instance.time_to_action,
                "period": self.instance.period,
            }
        instance_data.update(attrs)
        HabitValidator()(instance_data)
        return attrs
