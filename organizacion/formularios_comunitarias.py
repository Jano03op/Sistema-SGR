from django import forms
from .models import Delegacion, OrganizacionComunitaria


class OrganizacionComunitariaForm(forms.ModelForm):
    class Meta:
        model = OrganizacionComunitaria
        fields = ('nombre', 'delegacion', 'tipo', 'domicilio_legal', 'socios_activos', 'socios_detalle',
                  'fecha_constitucion', 'numero_registro_pj', 'fecha_inscripcion', 'registro_directorio')
        widgets = {
            'fecha_constitucion': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'fecha_inscripcion': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        if actor.rol in ('Delegado', 'Funcionario'):
            self.fields.pop('delegacion')
        else:
            self.fields['delegacion'].queryset = Delegacion.objects.filter(activa=True)

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        candidato = OrganizacionComunitaria(nombre=nombre)
        candidato.clean_fields(exclude=['delegacion'])
        if OrganizacionComunitaria.objects.filter(clave_nombre=candidato.clave_nombre).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Ya existe una organización con ese nombre.')
        return nombre
