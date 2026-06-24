def split_string(s, max_length):
    splited_string = [s[i:i + max_length] for i in range(0, len(s), max_length)]
    return splited_string