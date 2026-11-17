"""Endpoints de la API REST del SGR."""
from rest_framework import viewsets

from organizacion.models import Delegacion

from .serializers import DelegacionSerializer


# Tu DelegacionViewSet va aquí abajo.



class DelegacionViewSet(viewsets.ModelViewSet):
    queryset= Delegacion.objects.order_by('id')
    serializer_class= DelegacionSerializer
