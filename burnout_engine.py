
def calculate_burnout_risk(
    mood_score,
    sleep_hours,
    screen_time,
    discordance_score,
    text_emotion
):
    risk = 0

    # Mood score
    if mood_score <= 3:
        risk += 25
    elif mood_score <= 5:
        risk += 15
    elif mood_score <= 7:
        risk += 8

    # Sleep
    if sleep_hours < 5:
        risk += 25
    elif sleep_hours < 6:
        risk += 18
    elif sleep_hours < 7:
        risk += 10

    # Screen time
    if screen_time > 10:
        risk += 20
    elif screen_time > 8:
        risk += 12
    elif screen_time > 6:
        risk += 6

    # Text-face signal difference
    if discordance_score > 0.7:
        risk += 20
    elif discordance_score > 0.5:
        risk += 12
    elif discordance_score > 0.3:
        risk += 6

    # Text emotion
    negative_emotions = [
        "sadness", "fear", "anger", "disgust"
    ]

    if text_emotion in negative_emotions:
        risk += 10

    return min(risk, 100)


def risk_label(score):
    if score >= 70:
        return "Elevated Wellness Strain"
    elif score >= 40:
        return "Moderate Wellness Strain"
    else:
        return "Lower Wellness Strain"
