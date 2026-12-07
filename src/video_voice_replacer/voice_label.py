def voice_label(*, typed, resolved_id):
    if typed.casefold() == resolved_id.casefold():
        return typed
    label = f"{typed} ({resolved_id})"
    return label
