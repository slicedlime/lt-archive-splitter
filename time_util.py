def from_time_code(time_code: str | None, frame_rate: float) -> float | None:
    if time_code is None:
        return None

    sign = 1
    negative = time_code[0] == '-'
    if negative:
        time_code = time_code[1:]
        sign = -1

    parts = time_code.split(':')
    factor = 1
    frames = 0
    unit_count = len(parts)
    for index in range(unit_count):
        frames += factor * int(parts[-index - 1])
        factor *= 60 if index > 0 else frame_rate
    return sign * frames
