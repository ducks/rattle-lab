def run(head, size, a, b, push, value, field):
    slots = [a, b]
    result = 256
    if push and size < 2:
        slots[(head + size) % 2] = value
        size += 1
        result = 0
    elif not push and size:
        result = slots[head]
        size -= 1
        head = (head + 1) % 2
    return [head, size, *slots, result][field]
