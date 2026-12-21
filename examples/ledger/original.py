def run(source, destination, amount, field):
    if source < amount or destination + amount > 0xFFFFFFFF:
        return (source, destination, 0)[field]
    return (source - amount, destination + amount, 1)[field]
