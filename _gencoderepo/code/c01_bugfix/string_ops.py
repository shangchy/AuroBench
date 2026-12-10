def reverse_words(s):
    return ' '.join(s.split()[:-1])  # BUG: 丢最后一个词
