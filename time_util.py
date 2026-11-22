def from_time_code(time_code: str | None) -> int | None:
    if time_code is None:
        return None

    sign = 1
    negative = time_code[0] == '-'
    if negative:
        time_code = time_code[1:]
        sign = -1

    parts = time_code.split(':')
    factor = 1
    seconds = 0
    for index in range(len(parts)):
        seconds += factor * int(parts[-index - 1])
        factor *= 60
    return sign * seconds


def to_time_code(seconds: int | None) -> str | None:
    if seconds is None:
        return None

    time_code = '%02d' % (seconds % 60)
    remainder = int(seconds / 60)
    while remainder > 0:
        value = remainder % 60
        remainder = int(remainder / 60)
        time_code = '%02d' % value + ":" + time_code
    if seconds < 60:
        time_code = '0:' + time_code
    if time_code[0] == '0' and time_code[1] != ':':
        time_code = time_code[1:]
    return time_code
