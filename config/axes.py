def get_axes_username(request, credentials):
    credentials = credentials or {}

    username = (
        credentials.get("username")
        or credentials.get("phone")
        or request.POST.get("username")
        or request.POST.get("phone")
    )

    return username