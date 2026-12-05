def confirm_speech_cost(*, voice_id, character_count, estimated_dollars):
    print_speech_cost(
        voice_id=voice_id,
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    print("Continue? [y/N]")
    answer = input()
    accepted = _answer_accepts_cost(answer)
    return accepted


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


def confirm_sample_cost(*, voice_count, character_count, estimated_dollars):
    print_sample_cost(
        voice_count=voice_count,
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    print("Continue? [y/N]")
    answer = input()
    accepted = _answer_accepts_cost(answer)
    return accepted


def accept_sample_cost(*, voice_count, character_count, estimated_dollars):
    print_sample_cost(
        voice_count=voice_count,
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    return True


def accept_free_sample(*, voice_count, character_count, estimated_dollars):
    print("Free dry run. No speech is sent to xAI.")
    return True


def print_sample_cost(*, voice_count, character_count, estimated_dollars):
    if voice_count == 1:
        print("1 voice")
    else:
        print(f"{voice_count} voices")
    print(f"{character_count} characters")
    formatted_dollars = f"{estimated_dollars:.6f}"
    print(f"Estimated cost: ${formatted_dollars}")


def _answer_accepts_cost(answer):
    stripped = answer.strip()
    accepted = stripped.lower()
    if accepted == "y" or accepted == "yes":
        return True
    return False
