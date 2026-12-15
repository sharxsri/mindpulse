def calculate_burnout_risk(mood_score, sleep_hours, screen_time, discordance_score, text_emotion):
    risk = 0

    if mood_score <= 3:
        risk += 25
    elif mood_score <= 5:
        risk += 15
    elif mood_score <= 7:
        risk += 8

    if sleep_hours < 5:
        risk += 25
    elif sleep_hours < 6:
        risk += 18
    elif sleep_hours < 7:
        risk += 10

    if screen_time > 10:
        risk += 20
    elif screen_time > 8:
        risk += 12
    elif screen_time > 6:
        risk += 6

    if discordance_score > 0.7:
        risk += 20
    elif discordance_score > 0.5:
        risk += 12
    elif discordance_score > 0.3:
        risk += 6

    negative_emotions = ["sadness", "fear", "anger", "disgust"]

    if text_emotion in negative_emotions:
        risk += 10

    return min(risk, 100)


def risk_label(score):
    if score >= 70:
        return "High Risk"
    elif score >= 40:
        return "Moderate Risk"
    else:
        return "Low Risk"


score = calculate_burnout_risk(
    mood_score=4,
    sleep_hours=5.5,
    screen_time=9,
    discordance_score=0.62,
    text_emotion="sadness"
)

print("Burnout Risk Score:", score)
print("Risk Level:", risk_label(score))