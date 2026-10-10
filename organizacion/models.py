from django.db import models

# Create your models here.
#Definir un modelo para la organización
class Delegacion (models.Model):
    nombre =models.CharField(max_length=100,unique=True)
    activa=models.BooleanField(default=True)

    def __str__(self):
        return self.nombre

    def desactivar(self):
        self.activa=False
        self.save()

    def activar(self):
        self.activa=True
        self.save()

class Cargo (models.Model):
    nombre=models.CharField(max_length=100,unique=True)
    descripcion=models.TextField(blank=True)
    activo=models.BooleanField(default=True)

    def __str__(self):
        return self.nombre

    def desactivar(self):
        self.activo=False
        self.save()

    def activar(self):
        self.activo=True
        self.save()