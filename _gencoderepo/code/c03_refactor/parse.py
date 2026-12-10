def parse_kv(s):
    result = {}
    for part in s.split(','):
        if ':' in part:
            k, v = part.split(':', 1)
            result[k] = v
    return result
