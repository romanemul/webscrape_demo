from datetime import datetime, timedelta
from functools import wraps

def StopTimer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = datetime.now()
        result = func(*args, **kwargs)

        end = datetime.now()
        request_time = (end - start).total_seconds()
        print(f"cely cas requestu {request_time} sekund ")
        return result

    return wrapper

def TimerPause():
    start = datetime.now()

