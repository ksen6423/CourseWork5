from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from tracker.models import Habits
from tracker.paginators import HabitPagination
from tracker.permissions import IsOwnerOrReadOnly
from tracker.serializers import HabitSerializer


class HabitListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = HabitSerializer
    pagination_class = HabitPagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Habits.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PublicHabitListAPIView(generics.ListAPIView):
    serializer_class = HabitSerializer
    pagination_class = HabitPagination
    permission_classes = [IsAuthenticated]
    queryset = Habits.objects.filter(is_published=True)


class HabitRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = HabitSerializer
    queryset = Habits.objects.all()
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
