def confirm_speech_cost(*, voice_label, character_count, estimated_dollars):
    print_cost_summary(
        heading=f"Voice: {voice_label}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    accepted = ask_to_continue()
    return accepted


def accept_free_speech(*, voice_label, character_count, estimated_dollars):
    return True


def accept_speech_cost(*, voice_label, character_count, estimated_dollars):
    print_cost_summary(
        heading=f"Voice: {voice_label}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    return True


def print_speech_cost(*, voice_label, character_count, estimated_dollars):
    print_cost_summary(
        heading=f"Voice: {voice_label}",
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )


def confirm_sample_cost(*, voice_count, character_count, estimated_dollars):
    print_cost_summary(
        heading=sample_voice_heading(voice_count),
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    accepted = ask_to_continue()
    return accepted


def accept_sample_cost(*, voice_count, character_count, estimated_dollars):
    print_cost_summary(
        heading=sample_voice_heading(voice_count),
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    return True


def accept_free_sample(*, voice_count, character_count, estimated_dollars):
    print("Free dry run. No speech is sent to xAI.")
    return True


def print_cost_summary(*, heading, character_count, estimated_dollars):
    print(heading)
    print(f"{character_count} characters")
    formatted_dollars = f"{estimated_dollars:.6f}"
    print(f"Estimated cost: ${formatted_dollars}")


def ask_to_continue():
    print("Continue? [y/N]")
    answer = input()
    accepted = answer_accepts_cost(answer)
    return accepted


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
