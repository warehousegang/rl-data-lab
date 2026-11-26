def merge(intervals):
    """Merge overlapping or touching [start, end] intervals. Returns a new sorted list."""
    result = []
    for start, end in sorted(intervals, key=lambda iv: iv[0]):
        if result and start <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result
