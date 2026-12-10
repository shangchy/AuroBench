def is_valid_email(e):
    return '@' in e and '.' in e.split('@')[-1]
