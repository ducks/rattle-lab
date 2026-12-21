def run(granted, available, revoke, request, field):
    grants = {"other"}
    if granted:
        grants.add("claux.worker")
    if revoke:
        grants.discard("claux.worker")
    permits = available and "claux.worker" in grants and request == 0
    return int("claux.worker" in grants) if field else int(permits)
