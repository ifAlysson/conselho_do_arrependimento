from django.shortcuts import get_object_or_404, redirect, render
#from django.urls import reverse
#from django.utils.http import url_has_allowed_host_and_scheme
#from django.views.decorators.http import require_POST


def listar_turmas(request):
    return render(request, "turmas.html")


def upload_boletins(request):
    return render(request, "upload.html")
