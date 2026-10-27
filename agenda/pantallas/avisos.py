from ..models import Aviso


def avisar(destinatarios, mensaje, tipo=Aviso.Tipo.INFO, actividad=None):
    return [
        Aviso.objects.create(destinatario=d, mensaje=mensaje[:255], tipo=tipo, actividad=actividad)
        for d in destinatarios if d is not None
    ]


LIMITE = 12


def avisos_de(usuario, limite=LIMITE):
    return list(Aviso.objects.filter(destinatario=usuario).order_by("-creado", "-id")[:limite])


def sin_leer(usuario):
    return Aviso.objects.filter(destinatario=usuario, leido=False).count()


def marcar_leido(usuario, pk):
    return Aviso.objects.filter(destinatario=usuario, pk=pk).update(leido=True)
