from rest_framework import serializers
from organizacion.models import Delegacion


class DelegacionSerializer(serializers.ModelSerializer):
    class Meta:
        model= Delegacion
        fields = ["id","nombre","activa"]
        read_only_fields = ['id']