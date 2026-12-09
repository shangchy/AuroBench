def count_char(s, ch):
    return len(s) - len(s.replace(ch, 'a'))
