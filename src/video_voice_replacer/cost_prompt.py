def confirm_speech_cost(*, voice_id, character_count, estimated_dollars):
    print_speech_cost(
        voice_id=voice_id,
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    print("Continue? [y/N]")
    answer = input()
    stripped = answer.strip()
    accepted = stripped.lower()
    if accepted == "y" or accepted == "yes":
        return True
    return False


def accept_free_speech(*, voice_id, character_count, estimated_dollars):
    return True


def accept_speech_cost(*, voice_id, character_count, estimated_dollars):
    print_speech_cost(
        voice_id=voice_id,
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    return True


def print_speech_cost(*, voice_id, character_count, estimated_dollars):
    print(f"Voice: {voice_id}")
    print(f"{character_count} characters")
    formatted_dollars = f"{estimated_dollars:.6f}"
    print(f"Estimated cost: ${formatted_dollars}")
