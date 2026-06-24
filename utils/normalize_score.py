def normalize_score(original_score, reference_score):
    real_score = reference_score
    if reference_score == 0:
        return original_score  # 防止除数为0
    normalized_score=original_score / reference_score * 100

    return normalized_score

def real_normalize_score(original_score, reference_score):
    real_score = reference_score
    if reference_score == 0:
        return original_score  # 防止除数为0
    while real_score < original_score:
        real_score += reference_score

    return real_score