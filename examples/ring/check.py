from itertools import product


def cases():
    for h, n, a, b, op in product(range(2), range(3), (0, 255), (1, 254), range(2)):
        slots = [a, b]
        queue = (slots[h:] + slots[:h])[:n]
        new_head, result = h, 256
        if op and n < 2:
            queue.append(42)
            result = 0
        elif not op and n:
            result = queue.pop(0)
            new_head = 1 - h
        for i, v in enumerate(queue):
            slots[(i + new_head) % 2] = v
        for field, expected in enumerate([new_head, len(queue), *slots, result]):
            yield [h, n, a, b, op, 42, field], expected
