def confirm_speech_cost(*, voice_id, character_count, estimated_dollars):
    accepted = confirm_printed_cost(
        heading=f"Voice: {voice_id}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
        ask=True,
    )
    return accepted


def accept_free_speech(*, voice_id, character_count, estimated_dollars):
    return True


def accept_speech_cost(*, voice_id, character_count, estimated_dollars):
    accepted = confirm_printed_cost(
        heading=f"Voice: {voice_id}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
        ask=False,
    )
    return accepted


def print_speech_cost(*, voice_id, character_count, estimated_dollars):
    confirm_printed_cost(
        heading=f"Voice: {voice_id}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
        ask=False,
    )


def confirm_sample_cost(*, voice_count, character_count, estimated_dollars):
    accepted = confirm_printed_cost(
        heading=sample_voice_heading(voice_count),
        character_count=character_count,
        estimated_dollars=estimated_dollars,
        ask=True,
    )
    return accepted


def accept_sample_cost(*, voice_count, character_count, estimated_dollars):
    accepted = confirm_printed_cost(
        heading=sample_voice_heading(voice_count),
        character_count=character_count,
        estimated_dollars=estimated_dollars,
        ask=False,
    )
    return accepted


def accept_free_sample(*, voice_count, character_count, estimated_dollars):
    print("Free dry run. No speech is sent to xAI.")
    return True


def confirm_printed_cost(*, heading, character_count, estimated_dollars, ask):
    print(heading)
    print_estimated_cost(
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    if not ask:
        return True
    print("Continue? [y/N]")
    answer = input()
    accepted = answer_accepts_cost(answer)
    return accepted


def print_estimated_cost(*, character_count, estimated_dollars):
    print(f"{character_count} characters")
    formatted_dollars = f"{estimated_dollars:.6f}"
    print(f"Estimated cost: ${formatted_dollars}")


def sample_voice_heading(voice_count):
    if voice_count == 1:
        heading = "1 voice"
        return heading
    heading = f"{voice_count} voices"
    return heading


def answer_accepts_cost(answer):
    stripped = answer.strip()
    accepted = stripped.lower()
    if accepted == "y" or accepted == "yes":
        return True
    return False
