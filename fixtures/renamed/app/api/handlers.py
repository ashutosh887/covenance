from jsonfast import loads as fast_loads


def handle(body):
    return fast_loads(body)
