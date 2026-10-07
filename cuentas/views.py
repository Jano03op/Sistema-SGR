from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def login(request):
    """Mostrar la maqueta sin aceptar credenciales ni iniciar sesiones."""
    return render(request, 'cuentas/login.html')
