def format_time_label(seconds):
    total_tenths = int(round(float(seconds) * 10))
    if total_tenths < 0:
        total_tenths = 0
    minutes = total_tenths // 600
    remainder_tenths = total_tenths % 600
    whole_seconds = remainder_tenths // 10
    tenths = remainder_tenths % 10
    return f"{minutes}:{whole_seconds:02d}.{tenths}"
