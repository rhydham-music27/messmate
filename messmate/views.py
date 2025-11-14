from django.shortcuts import render


def custom_404(request, exception):
    context = {'path': request.path, 'exception': str(exception)}
    return render(request, '404.html', context=context, status=404)


def custom_500(request):
    try:
        context = {'path': request.path}
        return render(request, '500.html', context=context, status=500)
    except Exception:
        return render(request, '500.html', status=500)


def custom_403(request, exception):
    context = {'path': request.path, 'exception': str(exception)}
    return render(request, '403.html', context=context, status=403)


def custom_400(request, exception):
    context = {'path': request.path, 'exception': str(exception)}
    return render(request, '400.html', context=context, status=400)
